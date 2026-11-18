"""Process-local interview runtime: confirmed inputs outlive model operations.

Generation is asynchronous, so interruption never waits for the provider. The
existing loop validates generated content; this module owns delivery, history
and recording. It never invents scores, model output or user reflection.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from fde_profile import JobProfile

from .api.contracts import (
    AnswerSubmit,
    ApiError,
    DecisionTrace,
    FinalFeedbackState,
    GenerationTrace,
    InterviewCreate,
    InterviewResult,
    InterviewSnapshot,
    InterviewSummary,
    PersonaView,
    Question,
    ReflectionSubmit,
    SessionConfigView,
    SubmittedAnswer,
)
from .interview_feedback import practice_feedback
from .interview_loop import (
    InterviewDecisionError,
    InterviewLoop,
    InterviewModel,
    RepeatedQuestionError,
)
from .interview_recovery import restore_loop
from .interview_storage import InterviewStorageError, InterviewStore, StoredInterview
from .ollama_gateway import OllamaCallError, observe_responses
from .ollama_types import (
    ExperimentRequest,
    ExperimentResult,
    GenerationMetrics,
    ProviderExecution,
)
from .supervisor_feedback import request as feedback_request
from .supervisor_feedback import resolve as resolve_feedback

DEADLINE_MESSAGE = (
    "면접 제한 시간이 지났습니다. 최대 15분 안에서 진행하며, "
    "전송한 답변과 기록은 보존했습니다. 새 면접을 시작해 주세요."
)


class InterviewDeadlineElapsed(Exception):
    """A response arrived outside its session's absolute generation budget."""


class InterviewOperationError(ValueError):
    def __init__(self, message: str, *, missing: bool = False) -> None:
        super().__init__(message)
        self.status_code = 404 if missing else 409
        self.code: Literal["not_found", "conflict"] = (
            "not_found" if missing else "conflict"
        )


@dataclass
class Session:
    body: InterviewCreate
    loop: InterviewLoop
    submissions: list[SubmittedAnswer] = field(default_factory=list)
    task: asyncio.Task[None] | None = None
    interrupted: bool = False
    retry_pending: bool = False
    retry_answer: AnswerSubmit | None = None
    error: ApiError | None = None
    reflections: ReflectionSubmit | None = None
    model_calls: list[dict[str, Any]] = field(default_factory=list)
    resume_requests: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    deadline_expired: bool = False

    @property
    def deadline(self) -> datetime:
        return self.created_at + timedelta(seconds=self.body.duration_seconds)


class RecordedModel:
    def __init__(
        self,
        model: InterviewModel,
        session: Session,
        persist: Callable[[], None],
        clock: Callable[[], datetime],
    ) -> None:
        self.model = model
        self.session = session
        self.persist = persist
        self.clock = clock

    def _constrain_request(self, body: ExperimentRequest) -> ExperimentRequest:
        # Match constrained decoding to the loop's existing runtime limits.
        # Validation still rejects noncompliant providers; never rewrite output.
        body = body.model_copy(deep=True)
        schema = body.request.format
        loop = self.session.loop
        properties = schema.get("properties") if isinstance(schema, dict) else None
        action = properties.get("action") if isinstance(properties, dict) else None
        if isinstance(properties, dict) and isinstance(action, dict):
            if loop.followup_count >= loop.max_followups:
                action["enum"] = ["transition"]
                if loop.regular_count >= loop.max_regular:
                    properties["next_question"] = {"type": "null"}
        return body

    async def _within_deadline(self, body: ExperimentRequest) -> ExperimentResult:
        remaining = (self.session.deadline - self.clock()).total_seconds()
        if remaining <= 0:
            raise InterviewDeadlineElapsed
        budget = asyncio.timeout(remaining)
        try:
            async with budget:
                response = await self.model.chat(body)
        except TimeoutError:
            if budget.expired():
                raise InterviewDeadlineElapsed from None
            raise
        if budget.expired() or self.clock() >= self.session.deadline:
            raise InterviewDeadlineElapsed
        return response

    async def chat(self, body: ExperimentRequest) -> ExperimentResult:
        body = self._constrain_request(body)
        record: dict[str, Any] = {
            "request": body.model_dump(mode="json"),
            "started_at": datetime.now(UTC).isoformat(),
            "response": None,
            "outcome": "pending",
        }
        self.session.model_calls.append(record)
        self.persist()
        try:
            response = await self._within_deadline(body)
            record["response"] = response.model_dump(mode="json")
            if response.execution is not None:
                record["execution"] = response.execution.model_dump(mode="json")
            if self.session.interrupted:
                raise asyncio.CancelledError
            record["outcome"] = "returned"
            return response
        except (asyncio.CancelledError, InterviewDeadlineElapsed):
            record["outcome"] = "cancelled"
            raise
        except Exception as exc:
            record["outcome"] = "error"
            record["error_type"] = type(exc).__name__
            execution = getattr(exc, "execution", None)
            if isinstance(execution, ProviderExecution):
                record["execution"] = execution.model_dump(mode="json")
            raise
        finally:
            record["finished_at"] = datetime.now(UTC).isoformat()
            self.persist()


class InterviewSessions:
    def __init__(
        self,
        *,
        db_path: Path | None = None,
        retry_delay: float = 0.01,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._retry_delay = retry_delay
        self._clock = clock or (lambda: datetime.now(UTC))
        self._sessions: dict[str, Session] = {}
        self._creations: dict[str, tuple[str, str]] = {}
        self._store = InterviewStore(db_path) if db_path is not None else None
        self._archives = self._store.load() if self._store else {}
        self._feedback_tasks: dict[str, asyncio.Task[None]] = {}
        self._feedback: dict[str, FinalFeedbackState] = {}
        self._feedback_calls: dict[str, list[dict[str, Any]]] = {}
        for ident, record in self._archives.items():
            self._restore_feedback(ident, record)
            if record.snapshot.status not in {"completed", "interrupted"}:
                record.snapshot.status = "interrupted"
                record.snapshot.current_question = None
                record.snapshot.last_error = ApiError(
                    code="conflict",
                    message=(
                        "서버가 재시작되어 면접을 중단했습니다. "
                        "전송한 답변과 기록은 보존했습니다."
                    ),
                )
                record.summary.status = "interrupted"
                record.result.outcome = "interrupted"
                for call in record.model_calls:
                    if call.get("outcome") == "pending":
                        call["outcome"] = "cancelled"
                if self._store:
                    self._store.save(record)
            creation = record.configuration.creation_id
            if creation:
                self._creations[creation] = (
                    json.dumps(
                        record.configuration.model_dump(mode="json"), sort_keys=True
                    ),
                    ident,
                )

    def _restore_feedback(self, ident: str, record: StoredInterview) -> None:
        state = record.result.final_feedback
        if state.status == "generating":
            state = FinalFeedbackState(
                status="error",
                request_id=state.request_id,
                error=ApiError(
                    code="cancelled",
                    message=(
                        "서버가 재시작되어 최종 피드백 생성을 멈췄습니다."
                        " 기록은 보존했으며 다시 요청할 수 있습니다."
                    ),
                    retryable=True,
                ),
            )
            record.result.final_feedback = state
            for call in record.feedback_calls:
                if call.get("outcome") == "pending":
                    call["outcome"] = "cancelled"
            if self._store:
                self._store.save(record)
        self._feedback[ident] = state.model_copy(deep=True)
        self._feedback_calls[ident] = deepcopy(record.feedback_calls)

    def _persist(self, ident: str) -> None:
        session = self._sessions.get(ident)
        if self._store is None or session is None:
            return
        snapshot = self.get(ident)
        self._store.save(
            StoredInterview(
                summary=self._summary(ident, session),
                snapshot=snapshot,
                result=self._result_value(ident, snapshot),
                profile=session.loop.profile.model_dump(mode="json", by_alias=True),
                configuration=session.body,
                model_calls=session.model_calls,
                resume_requests=session.resume_requests,
                feedback_calls=self._feedback_calls.get(ident, []),
            )
        )

    def _archived(self, ident: str) -> StoredInterview:
        try:
            return self._archives[ident]
        except KeyError as exc:
            raise InterviewOperationError(
                "면접 기록을 찾을 수 없습니다.", missing=True
            ) from exc

    def _session(self, ident: str) -> Session:
        try:
            return self._sessions[ident]
        except KeyError as exc:
            raise InterviewOperationError(
                "면접 기록을 찾을 수 없습니다.", missing=True
            ) from exc

    def create(
        self, profile: JobProfile, body: InterviewCreate, model: InterviewModel
    ) -> InterviewSnapshot:
        fingerprint = json.dumps(body.model_dump(mode="json"), sort_keys=True)
        if body.creation_id and body.creation_id in self._creations:
            previous, ident = self._creations[body.creation_id]
            if previous != fingerprint:
                raise InterviewOperationError(
                    "같은 시작 요청에 다른 자료를 사용할 수 없습니다."
                )
            self._persist(ident)
            return self.get(ident)
        if not body.materials_text.strip():
            raise InterviewOperationError("지원 자료를 입력해 주세요.")
        loop = InterviewLoop(
            profile,
            body.materials_text,
            body.config,
            model,
            max_regular=body.max_regular,
            max_followups=body.max_followups,
            context_policy=body.context_policy,
        )
        session = Session(
            body=body.model_copy(deep=True), loop=loop, created_at=self._clock()
        )
        loop.model = RecordedModel(
            model, session, lambda: self._persist(loop.interview_id), self._clock
        )
        self._sessions[loop.interview_id] = session
        if body.creation_id:
            self._creations[body.creation_id] = (fingerprint, loop.interview_id)
        self._persist(loop.interview_id)
        session.task = asyncio.create_task(self._generate(session))
        return self.get(loop.interview_id)

    def _expire(self, session: Session, *, force: bool = False) -> bool:
        if (
            session.deadline_expired
            or session.loop.status == "completed"
            or (not force and self._clock() < session.deadline)
        ):
            return False
        session.deadline_expired = True
        session.interrupted = True
        session.retry_pending = False
        session.error = ApiError(code="conflict", message=DEADLINE_MESSAGE)
        if session.task and session.task is not asyncio.current_task():
            session.task.cancel()
        return True

    def _require_time(self, session: Session) -> None:
        if self._expire(session) or session.deadline_expired:
            self._persist(session.loop.interview_id)
            raise InterviewOperationError(DEADLINE_MESSAGE)

    @staticmethod
    def _session_config(body: InterviewCreate) -> SessionConfigView:
        return SessionConfigView(
            max_regular=body.max_regular,
            max_followups=body.max_followups,
            duration_seconds=body.duration_seconds,
            context_policy=body.context_policy,
            supervisor_style=body.supervisor_style,
        )

    @staticmethod
    def _execution(call: dict[str, Any]) -> ProviderExecution | None:
        value = call.get("execution")
        if value is None and isinstance(call.get("response"), dict):
            value = call["response"].get("execution")
        if value is None:
            return None
        try:
            return ProviderExecution.model_validate(value)
        except ValueError:
            return None

    @classmethod
    def _generation_trace(cls, calls: list[dict[str, Any]]) -> list[GenerationTrace]:
        traces = []
        for call in calls:
            request = call["request"]
            messages = request.get("request", {}).get("messages", [])
            contents = [message.get("content") for message in messages]
            characters = (
                sum(len(content) for content in contents)
                if contents and all(isinstance(content, str) for content in contents)
                else None
            )
            response = call.get("response")
            raw_metrics = (
                response.get("metrics") if isinstance(response, dict) else None
            )
            try:
                metrics = (
                    GenerationMetrics.model_validate(raw_metrics)
                    if isinstance(raw_metrics, dict)
                    else None
                )
            except ValueError:
                metrics = None
            policy: Literal["full", "source_refs_v1"] = "full"
            for message in messages:
                if message.get("role") != "user":
                    continue
                try:
                    payload = json.loads(message.get("content", ""))
                except (ValueError, TypeError):
                    continue
                context = payload.get("context") if isinstance(payload, dict) else None
                if (
                    isinstance(context, dict)
                    and context.get("context_policy") == "source_refs_v1"
                ):
                    policy = "source_refs_v1"
                break
            traces.append(
                GenerationTrace(
                    request_id=request["request_id"],
                    outcome=call.get("outcome", "error"),
                    execution=cls._execution(call),
                    metrics=metrics,
                    input_characters=characters,
                    context_policy=policy,
                )
            )
        return traces

    @staticmethod
    def _decision_traces(session: Session) -> list[DecisionTrace]:
        return [
            DecisionTrace(
                question_id=d.question_id,
                submission_id=d.submission_id,
                action=d.action,
                observed_quote=d.observed_quote,
                observation=d.observation,
                unknowns=d.unknowns,
                reason=d.reason,
                bases=list(d.bases),
                request_id=d.request_id,
            )
            for d in session.loop.decisions
        ]

    async def _recover_transient(
        self,
        session: Session,
        answer: AnswerSubmit | None,
        exc: OllamaCallError,
        attempt: int,
    ) -> bool:
        execution = getattr(exc, "execution", None)
        if execution is None and session.model_calls:
            execution = self._execution(session.model_calls[-1])
        groq_attempted = isinstance(execution, ProviderExecution) and any(
            item.provider == "groq" for item in execution.attempts
        )
        if groq_attempted or exc.code in {
            "authentication",
            "rate_limit",
            "provider_configuration",
        }:
            session.retry_pending = True
            session.retry_answer = answer.model_copy(deep=True) if answer else None
            session.error = ApiError(
                code=exc.code,
                request_id=exc.request_id,
                retryable=exc.code not in {"authentication", "provider_configuration"},
                message=(
                    "모델 응답을 확인하지 못했습니다. 입력과 기록은 보존했습니다. "
                    "자동 호출을 반복하지 않으며 연결·키·사용 한도를 확인해 주세요."
                ),
            )
            return False
        if exc.code == "context_limit":
            session.retry_pending = True
            session.retry_answer = answer.model_copy(deep=True) if answer else None
            session.error = ApiError(
                code="context_limit",
                retryable=True,
                request_id=exc.request_id,
                message=(
                    "참고 자료와 대화가 모델 수용량을 넘었습니다. "
                    "입력과 기록은 보존했습니다. "
                    "면접을 중단한 뒤 자료를 줄이거나 "
                    "수용량을 늘려 새 면접을 시작해 주세요."
                ),
            )
            return False
        if exc.code not in {
            "connection",
            "timeout",
            "overloaded",
            "host_resolution",
            "invalid_output",
        }:
            if attempt == 0:
                return True
            raise exc
        if attempt < (1 if exc.code == "invalid_output" else 2):
            session.error = ApiError(
                code=exc.code,
                message=("모델 응답을 다시 확인하고 있습니다. 답변은 보존됩니다."),
                request_id=exc.request_id,
                retryable=True,
            )
            await asyncio.sleep(self._retry_delay * (2**attempt))
            return True
        session.retry_pending = True
        session.retry_answer = answer.model_copy(deep=True) if answer else None
        session.error = ApiError(
            code=exc.code,
            message=(
                "모델 응답을 확인하지 못했습니다. 답변은 보존했으며 "
                "응답 다시 받기로 이어갈 수 있습니다."
            ),
            request_id=exc.request_id,
            retryable=True,
        )
        return False

    async def _attempt_generation(
        self,
        session: Session,
        answer: AnswerSubmit | None,
    ) -> None:
        repeated_question_id = None
        for attempt in range(3):
            if self._expire(session) or session.interrupted:
                return
            try:
                if answer is None:
                    await session.loop.start()
                else:
                    await session.loop.submit_answer(
                        answer.question_id,
                        answer.submission_id,
                        answer.text,
                        repeated_question_id=repeated_question_id,
                    )
                session.retry_pending = False
                session.retry_answer = None
                session.error = None
                return
            except (asyncio.CancelledError, InterviewDeadlineElapsed):
                raise
            except (OllamaCallError, InterviewDecisionError) as exc:
                if isinstance(exc, RepeatedQuestionError):
                    repeated_question_id = exc.question_id
                error = (
                    exc
                    if isinstance(exc, OllamaCallError)
                    else OllamaCallError(
                        "invalid_output", "Invalid interview evidence.", retryable=True
                    )
                )
                if await self._recover_transient(session, answer, error, attempt):
                    continue
                return
            except Exception:
                if attempt >= 1:
                    session.error = ApiError(
                        code="invalid_output",
                        message=(
                            "면접 응답을 만들지 못했습니다. "
                            "전송한 내용과 기록은 보존했습니다."
                        ),
                        retryable=False,
                    )
                    session.interrupted = True
                    return

    async def _generate(
        self, session: Session, answer: AnswerSubmit | None = None
    ) -> None:
        try:
            await self._attempt_generation(session, answer)
        except InterviewDeadlineElapsed:
            self._expire(session, force=True)
        except OllamaCallError as exc:
            session.error = ApiError(
                code=exc.code, message=exc.message, request_id=exc.request_id
            )
            session.interrupted = True
        except asyncio.CancelledError:
            # A stopped session owns its terminal state, even if a provider is late.
            session.interrupted = True
        finally:
            if session.task is asyncio.current_task():
                session.task = None
            try:
                self._persist(session.loop.interview_id)
            except InterviewStorageError:
                session.interrupted = True
                session.error = ApiError(
                    code="storage_unavailable",
                    message=(
                        "면접 기록을 저장하지 못했습니다. 저장 공간을 확인해 주세요."
                    ),
                )

    def get(self, ident: str) -> InterviewSnapshot:
        if ident not in self._sessions:
            record = self._archived(ident)
            snapshot = record.snapshot.model_copy(deep=True)
            snapshot.session_config = self._session_config(record.configuration)
            snapshot.server_time = self._clock()
            snapshot.interview_deadline = record.summary.created_at + timedelta(
                seconds=record.configuration.duration_seconds
            )
            snapshot.decisions = record.result.decisions
            snapshot.generation_trace = self._generation_trace(record.model_calls)
            return snapshot.model_copy(deep=True)
        session = self._session(ident)
        if self._expire(session):
            self._persist(ident)
        loop = session.loop
        questions = [
            Question(
                question_id=q.question_id,
                bundle_id=q.bundle_id,
                kind="regular" if q.kind == "regular" else "clarification",
                text=q.text,
                intent=q.intent,
                bases=list(q.bases),
            )
            for q in loop.questions
        ]
        status = (
            "interrupted"
            if session.interrupted
            else "generating"
            if session.task
            else "completed"
            if loop.status == "completed"
            else "ready"
        )
        current = (
            None
            if session.interrupted or loop.current_question is None
            else next(
                q
                for q in questions
                if q.question_id == loop.current_question.question_id
            )
        )
        return InterviewSnapshot(
            interview_id=ident,
            profile_id=loop.profile.profile_id,
            profile_version=loop.profile.profile_version,
            status=status,
            persona=PersonaView(
                persona_id=loop.profile.persona.persona_id,
                role=loop.profile.persona.role,
                objective=loop.profile.persona.objective,
                tone=list(loop.profile.persona.tone),
                questioning_style=list(loop.profile.persona.questioning_style),
                competency_priority=list(loop.profile.persona.priority_competency_ids),
                clarification_style=loop.profile.persona.clarification_style,
            ),
            session_config=self._session_config(session.body),
            current_question=current,
            regular_question_count=loop.regular_count,
            submitted_answers=[a.model_copy(deep=True) for a in session.submissions],
            server_time=self._clock(),
            question_deadline=None,
            interview_deadline=session.deadline,
            questions=questions,
            last_error=session.error,
            decisions=self._decision_traces(session),
            generation_trace=self._generation_trace(session.model_calls),
        ).model_copy(deep=True)

    def _summary(self, ident: str, session: Session) -> InterviewSummary:
        return InterviewSummary(
            interview_id=ident,
            profile_id=session.loop.profile.profile_id,
            profile_version=session.loop.profile.profile_version,
            company=session.loop.profile.job.company,
            title=session.loop.profile.job.title,
            status=self.get(ident).status,
            created_at=session.created_at,
        )

    def list(self) -> list[InterviewSummary]:
        values = [r.summary.model_copy(deep=True) for r in self._archives.values()]
        values.extend(
            self._summary(ident, session) for ident, session in self._sessions.items()
        )
        return sorted(values, key=lambda value: value.created_at, reverse=True)

    def submit(self, ident: str, body: AnswerSubmit) -> InterviewSnapshot:
        if ident in self._archives:
            raise InterviewOperationError("종료된 면접에는 답변을 추가할 수 없습니다.")
        session = self._session(ident)
        self._require_time(session)
        for previous in session.submissions:
            if previous.submission_id == body.submission_id:
                if previous.model_dump(exclude={"received_at"}) != body.model_dump():
                    raise InterviewOperationError(
                        "같은 전송 ID에 다른 답변을 사용할 수 없습니다."
                    )
                self._persist(ident)
                return self.get(ident)
        if session.retry_pending:
            raise InterviewOperationError(
                "보존된 답변의 응답을 다시 받은 뒤 새 답변을 보내 주세요."
            )
        if session.interrupted or session.loop.status != "active" or session.task:
            raise InterviewOperationError("현재 답변을 받는 상태가 아닙니다.")
        question = session.loop.current_question
        if question is None or question.question_id != body.question_id:
            raise InterviewOperationError("현재 질문에 대한 답변만 전송할 수 있습니다.")
        if not body.text.strip():
            raise InterviewOperationError("답변을 입력해 주세요.")
        session.submissions.append(
            SubmittedAnswer(**body.model_dump(), received_at=self._clock())
        )
        self._persist(ident)
        session.task = asyncio.create_task(
            self._generate(session, body.model_copy(deep=True))
        )
        return self.get(ident)

    def resume(
        self, ident: str, request_id: str, model: InterviewModel
    ) -> InterviewSnapshot:
        if ident in self._sessions:
            session = self._sessions[ident]
            self._require_time(session)
            if request_id in session.resume_requests:
                return self.get(ident)
            if not session.interrupted:
                raise InterviewOperationError("중단된 면접만 이어갈 수 있습니다.")
            self._persist(ident)
            record = StoredInterview(
                summary=self._summary(ident, session),
                snapshot=self.get(ident),
                result=self.result(ident),
                profile=session.loop.profile.model_dump(mode="json", by_alias=True),
                configuration=session.body,
                model_calls=session.model_calls,
                resume_requests=session.resume_requests,
                feedback_calls=self._feedback_calls.get(ident, []),
            )
        else:
            record = self._archived(ident)
            deadline = record.summary.created_at + timedelta(
                seconds=record.configuration.duration_seconds
            )
            if self._clock() >= deadline:
                raise InterviewOperationError(DEADLINE_MESSAGE)
            if request_id in record.resume_requests:
                return self.get(ident)
        try:
            loop, pending = restore_loop(record, model)
        except ValueError as exc:
            raise InterviewOperationError(
                "이 기록은 이어갈 수 없습니다. "
                "완료·회고 상태와 기록 연결을 확인해 주세요."
            ) from exc
        restored = Session(
            body=record.configuration.model_copy(deep=True),
            loop=loop,
            submissions=[
                a.model_copy(deep=True) for a in record.snapshot.submitted_answers
            ],
            model_calls=deepcopy(record.model_calls),
            created_at=record.summary.created_at,
            resume_requests=[*record.resume_requests, request_id],
        )
        loop.model = RecordedModel(
            model, restored, lambda: self._persist(ident), self._clock
        )
        self._sessions[ident] = restored
        self._archives.pop(ident, None)
        self._persist(ident)
        if pending is not None or not loop.questions:
            restored.task = asyncio.create_task(self._generate(restored, pending))
        return self.get(ident)

    def retry(self, ident: str) -> InterviewSnapshot:
        session = self._session(ident)
        self._require_time(session)
        if session.error is not None and not session.error.retryable:
            raise InterviewOperationError(
                "모델 설정과 인증을 확인한 뒤 새 면접을 시작해 주세요."
            )
        if session.interrupted or session.loop.status == "completed":
            raise InterviewOperationError("종료된 면접은 재시도할 수 없습니다.")
        if session.task:
            return self.get(ident)
        if not session.retry_pending:
            raise InterviewOperationError("다시 받을 응답이 없습니다.")
        session.error = None
        session.task = asyncio.create_task(
            self._generate(session, session.retry_answer)
        )
        return self.get(ident)

    def interrupt(self, ident: str) -> InterviewSnapshot:
        if ident in self._archives:
            return self.get(ident)
        session = self._session(ident)
        if session.loop.status == "completed" and not session.task:
            return self.get(ident)
        session.interrupted = True
        if session.task:
            session.task.cancel()
        self._persist(ident)
        return self.get(ident)

    def result(self, ident: str) -> InterviewResult:
        if ident not in self._sessions:
            value = self._archived(ident).result.model_copy(deep=True)
            value.final_feedback = self._feedback.get(
                ident, value.final_feedback
            ).model_copy(deep=True)
            return value
        snapshot = self.get(ident)
        if snapshot.status not in {"completed", "interrupted"}:
            raise InterviewOperationError("면접을 마친 뒤 결과를 볼 수 있습니다.")
        return self._result_value(ident, snapshot)

    def _result_value(self, ident: str, snapshot: InterviewSnapshot) -> InterviewResult:
        session = self._session(ident)
        result = InterviewResult(
            interview_id=ident,
            outcome="interrupted" if session.interrupted else "deferred",
            score=None,
            assessments=[],
            feedback=None,
            final_feedback=self._feedback.get(ident, FinalFeedbackState()),
            questions=snapshot.questions,
            submitted_answers=snapshot.submitted_answers,
            decisions=snapshot.decisions,
            pre_reflections=list(session.body.pre_reflections),
            reflections=[]
            if session.reflections is None
            else session.reflections.items,
            reflection_submitted=session.reflections is not None,
        ).model_copy(deep=True)
        result.practice_feedback = practice_feedback(result)
        return result

    def _save_feedback(self, ident: str, state: FinalFeedbackState) -> None:
        self._feedback[ident] = state
        if ident in self._sessions:
            self._persist(ident)
        else:
            record = self._archived(ident).model_copy(deep=True)
            record.result.final_feedback = state.model_copy(deep=True)
            record.feedback_calls = deepcopy(self._feedback_calls.get(ident, []))
            if self._store:
                self._store.save(record)
            self._archives[ident] = record

    def generate_feedback(self, ident: str, model: InterviewModel) -> InterviewResult:
        result = self.result(ident)
        if self.get(ident).status != "completed" or not result.reflection_submitted:
            raise InterviewOperationError("면접을 완료한 뒤 회고를 제출해 주세요.")
        if not result.submitted_answers:
            raise InterviewOperationError("피드백을 만들 답변이 없습니다.")
        if result.final_feedback.status in {"ready", "generating"}:
            return result
        if ident in self._sessions:
            profile = self._sessions[ident].loop.profile
            configuration = self._sessions[ident].body
        else:
            record = self._archived(ident)
            profile = JobProfile.model_validate(record.profile)
            configuration = record.configuration
        request = feedback_request(
            result,
            profile,
            configuration.config,
            str(uuid4()),
            supervisor_style=configuration.supervisor_style,
        )
        previous = self._feedback.get(ident, FinalFeedbackState())
        try:
            self._save_feedback(
                ident,
                FinalFeedbackState(status="generating", request_id=request.request_id),
            )
        except InterviewStorageError:
            self._feedback[ident] = previous
            raise
        self._feedback_tasks[ident] = asyncio.create_task(
            self._generate_feedback(ident, model, request, result)
        )
        return self.result(ident)

    async def _generate_feedback(
        self,
        ident: str,
        model: InterviewModel,
        request: ExperimentRequest,
        result: InterviewResult,
    ) -> None:
        call: dict[str, Any] = {
            "request": request.model_dump(mode="json"),
            "response": None,
            "started_at": datetime.now(UTC).isoformat(),
            "outcome": "pending",
            "raw_responses": [],
        }
        self._feedback_calls.setdefault(ident, []).append(call)
        state = FinalFeedbackState(status="generating", request_id=request.request_id)
        try:
            self._save_feedback(ident, state)
            with observe_responses(
                lambda response: call["raw_responses"].append(
                    {
                        "status_code": response.status_code,
                        "body": response.body.decode("utf-8", errors="replace"),
                    }
                )
            ):
                response = await model.chat(request)
            call["response"] = response.model_dump(mode="json")
            if response.request_id != request.request_id:
                raise ValueError("Feedback response identity mismatch")
            content = resolve_feedback(response.value, result)
            state = FinalFeedbackState(
                status="ready", content=content, request_id=request.request_id
            )
            call["outcome"] = "returned"
        except asyncio.CancelledError:
            call["outcome"] = "cancelled"
            state = FinalFeedbackState(
                status="error",
                request_id=request.request_id,
                error=ApiError(
                    code="cancelled",
                    message=(
                        "최종 피드백 생성이 중단되었습니다."
                        " 면접 기록은 보존했으며 다시 요청할 수 있습니다."
                    ),
                    retryable=True,
                ),
            )
        except Exception as exc:
            call["outcome"] = "error"
            call["error_type"] = type(exc).__name__
            error = (
                ApiError(
                    code=exc.code,
                    message=exc.message,
                    request_id=exc.request_id,
                    retryable=exc.retryable or exc.code == "invalid_output",
                )
                if isinstance(exc, OllamaCallError)
                else ApiError(
                    code="invalid_output",
                    message=(
                        "최종 피드백을 확인하지 못했습니다."
                        " 면접 기록은 보존했습니다. 다시 요청해 주세요."
                    ),
                    retryable=True,
                )
            )
            state = FinalFeedbackState(
                status="error", error=error, request_id=request.request_id
            )
        finally:
            call["finished_at"] = datetime.now(UTC).isoformat()
            # Deleting a record must not let a late response recreate it.
            if ident in self._feedback:
                try:
                    self._save_feedback(ident, state)
                except InterviewStorageError:
                    self._feedback[ident] = FinalFeedbackState(
                        status="error",
                        error=ApiError(
                            code="storage_unavailable",
                            message=(
                                "최종 피드백 저장에 실패했습니다."
                                " 저장 공간을 확인한 뒤 다시 요청해 주세요."
                            ),
                            retryable=True,
                        ),
                    )
            self._feedback_tasks.pop(ident, None)

    def reflect(self, ident: str, body: ReflectionSubmit) -> InterviewResult:
        self.result(ident)
        if ident not in self._sessions:
            record = self._archived(ident).model_copy(deep=True)
            references = {a.submission_id for a in record.result.submitted_answers}
            if any(item.submission_id not in references for item in body.items):
                raise InterviewOperationError(
                    "회고를 실제 전송한 답변에 연결해 주세요."
                )
            if (
                record.result.reflection_submitted
                and record.result.reflections != body.items
            ):
                raise InterviewOperationError(
                    "제출한 회고는 보존됩니다. 새 제출로 덮어쓸 수 없습니다."
                )
            record.result.reflections = body.model_copy(deep=True).items
            record.result.reflection_submitted = True
            record.result.practice_feedback = practice_feedback(record.result)
            if self._store:
                self._store.save(record)
            self._archives[ident] = record
            return self.result(ident)
        session = self._session(ident)
        references = {a.submission_id for a in session.submissions}
        if any(item.submission_id not in references for item in body.items):
            raise InterviewOperationError("회고를 실제 전송한 답변에 연결해 주세요.")
        if session.reflections is not None and session.reflections != body:
            raise InterviewOperationError(
                "제출한 회고는 보존됩니다. 새 제출로 덮어쓸 수 없습니다."
            )
        session.reflections = body.model_copy(deep=True)
        self._persist(ident)
        return self.result(ident)

    def export(self, ident: str) -> dict[str, Any]:
        if ident not in self._sessions:
            value = deepcopy(self._archived(ident).export())
            value["result"] = self.result(ident).model_dump(mode="json")
            value["feedback_calls"] = deepcopy(self._feedback_calls.get(ident, []))
            return value
        session = self._session(ident)
        snapshot = self.get(ident)
        terminal = snapshot.status in {"completed", "interrupted"}
        return deepcopy(
            {
                "schema_version": "1.0.0",
                "interview_id": ident,
                "storage": "local_sqlite" if self._store else "server_process_memory",
                "evaluation_policy": "development-v0.2",
                "evaluation_status": "ungraded",
                "materials_text": session.body.materials_text,
                "profile": session.loop.profile.model_dump(mode="json", by_alias=True),
                "configuration": session.body.model_dump(mode="json"),
                "snapshot": snapshot.model_dump(mode="json"),
                "model_calls": session.model_calls,
                "feedback_calls": self._feedback_calls.get(ident, []),
                "result": self.result(ident).model_dump(mode="json")
                if terminal
                else None,
                "missing_evaluation_inputs": [
                    "raw_job_description",
                    "semantic_judgments",
                ],
            }
        )

    def delete(self, ident: str) -> None:
        if self.get(ident).status not in {"completed", "interrupted"}:
            raise InterviewOperationError("진행 중인 면접은 중단한 뒤 삭제해 주세요.")
        if self._store:
            self._store.delete(ident)
        feedback_task = self._feedback_tasks.pop(ident, None)
        if feedback_task:
            feedback_task.cancel()
        self._feedback.pop(ident, None)
        self._feedback_calls.pop(ident, None)
        self._sessions.pop(ident, None)
        self._archives.pop(ident, None)
        self._creations = {k: v for k, v in self._creations.items() if v[1] != ident}

    async def close(self) -> None:
        feedback_tasks = list(self._feedback_tasks.values())
        for task in feedback_tasks:
            task.cancel()
        if feedback_tasks:
            await asyncio.gather(*feedback_tasks, return_exceptions=True)
        tasks = [s.task for s in self._sessions.values() if s.task is not None]
        for session in self._sessions.values():
            if session.loop.status != "completed":
                session.interrupted = True
            if session.task:
                session.task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        for ident in self._sessions:
            self._persist(ident)
