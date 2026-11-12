import { useCallback, useEffect, useRef, useState } from "react";
import { ApiRequestError } from "../../api/client";
import { useDrafts } from "../interview/draftContext";
import { profileApi } from "./api";
import type { ProfileDetail, ProfileSummary } from "./types";

type Status = "loading" | "ready" | "error";
function label(profile: ProfileSummary) {
  return `${profile.company ?? "회사 미기재"} · ${profile.title ?? "직무명 미기재"}`;
}
function errorText(error: unknown) {
  return error instanceof ApiRequestError ? error.message : "프로필을 불러올 수 없습니다.";
}

export default function Preparation({
  active,
  onPreview,
  onStart,
}: {
  active: boolean;
  onPreview?: (profile: ProfileSummary) => void;
  onStart?: (profiles: ProfileSummary[], materials: string) => void;
}) {
  const { seed, save } = useDrafts();
  const stored = seed.preparation as { selected?: unknown; materials?: unknown } | undefined;
  const [profiles, setProfiles] = useState<ProfileSummary[]>([]);
  const [listStatus, setListStatus] = useState<Status>("loading");
  const [listError, setListError] = useState("");
  const [selected, setSelected] = useState<string[]>(
    Array.isArray(stored?.selected)
      ? stored.selected.filter((id): id is string => typeof id === "string")
      : [],
  );
  const [materials, setMaterials] = useState(
    typeof stored?.materials === "string" ? stored.materials : "",
  );
  const [fileError, setFileError] = useState("");
  const fileGeneration = useRef(0);
  const [detail, setDetail] = useState<ProfileDetail | null>(null);
  const [detailStatus, setDetailStatus] = useState<Status | null>(null);
  const [detailError, setDetailError] = useState("");
  const detailTarget = useRef<ProfileSummary | null>(null);
  const [reload, setReload] = useState(0);
  const lifetime = useRef<AbortController | null>(null);
  const detailGeneration = useRef(0);

  const loadDetail = useCallback(async (profile: ProfileSummary) => {
    const generation = ++detailGeneration.current;
    detailTarget.current = profile;
    setDetail(null);
    setDetailStatus("loading");
    setDetailError("");
    try {
      const result = await profileApi.detail(profile.profile_id);
      if (lifetime.current?.signal.aborted || generation !== detailGeneration.current) return;
      setDetail(result);
      setDetailStatus("ready");
    } catch (error) {
      if (lifetime.current?.signal.aborted || generation !== detailGeneration.current) return;
      setDetailError(errorText(error));
      setDetailStatus("error");
    }
  }, []);

  function refreshList() {
    // A new list snapshot invalidates every outstanding/detail snapshot.
    ++detailGeneration.current;
    setDetail(null);
    setDetailStatus(null);
    setListStatus("loading");
    setListError("");
    setReload((value) => value + 1);
  }

  useEffect(() => {
    const requestLifetime = new AbortController();
    lifetime.current = requestLifetime;
    profileApi
      .list()
      .then((result) => {
        if (requestLifetime.signal.aborted) return;
        setProfiles(result);
        setSelected((ids) => ids.filter((id) => result.some((item) => item.profile_id === id)));
        setListStatus("ready");
        const target = result.find((item) => item.profile_id === detailTarget.current?.profile_id);
        if (target) void loadDetail(target);
        else detailTarget.current = null;
      })
      .catch((error: unknown) => {
        if (requestLifetime.signal.aborted) return;
        setListError(errorText(error));
        setListStatus("error");
      });
    return () => requestLifetime.abort();
  }, [reload, loadDetail]);

  useEffect(
    () => () => {
      ++fileGeneration.current;
    },
    [],
  );

  async function attachResume(file: File | undefined) {
    const epoch = ++fileGeneration.current;
    if (!file) return;
    if (!/\.(txt|md|markdown)$/i.test(file.name) || file.size > 1024 * 1024) {
      setFileError("1MB 이하의 TXT 또는 Markdown 원문 파일을 선택해 주세요.");
      return;
    }
    try {
      const text = await file.text();
      if (epoch !== fileGeneration.current) return;
      setMaterials(text);
      setFileError("");
    } catch {
      if (epoch === fileGeneration.current)
        setFileError("파일을 읽지 못했습니다. 원문을 붙여넣을 수도 있습니다.");
    }
  }

  useEffect(() => {
    save("preparation", { selected, materials }, !!materials || !!selected.length);
  }, [selected, materials, save]);

  const locked = listStatus !== "ready";
  const first = profiles.find((item) => item.profile_id === selected[0]);
  return (
    <main className="prepare-grid" style={{ display: active ? undefined : "none" }}>
      <section className="panel jobs" aria-label="JD 선택">
        <h2>
          <span className="zone">jobs</span>JD 선택
        </h2>
        <p className="muted">선택한 순서대로 독립된 면접을 준비합니다.</p>
        <button disabled={listStatus === "loading"} onClick={refreshList}>
          {listStatus === "error" ? "목록 다시 시도" : "목록 새로고침"}
        </button>
        {listStatus === "loading" && <p role="status">목록을 불러오는 중…</p>}
        {listStatus === "error" && <p role="alert">{listError}</p>}
        {listStatus === "ready" && profiles.length === 0 && <p>선택 가능한 JD가 없습니다.</p>}
        <div className="profile-list">
          {profiles.map((profile) => (
            <article className="profile-card" key={profile.profile_id}>
              <label className="job">
                <input
                  type="checkbox"
                  aria-label={label(profile)}
                  disabled={locked}
                  checked={selected.includes(profile.profile_id)}
                  onChange={() => {
                    if (locked) return;
                    setSelected((ids) =>
                      ids.includes(profile.profile_id)
                        ? ids.filter((id) => id !== profile.profile_id)
                        : [...ids, profile.profile_id],
                    );
                    void loadDetail(profile);
                  }}
                />
                <span>
                  <strong>{label(profile)}</strong>
                  <small>가상 면접관 · {profile.persona_role}</small>
                  <small>프로필 {profile.profile_version}</small>
                </span>
              </label>
              <button
                disabled={locked}
                aria-label={`${label(profile)} 상세`}
                onClick={() => void loadDetail(profile)}
              >
                상세
              </button>
            </article>
          ))}
        </div>
        <label className="field">
          새 JD 원문
          <textarea disabled placeholder="프로필 생성 미구현" />
        </label>
      </section>
      <section className="panel materials" aria-label="지원 자료">
        <h2>
          <span className="zone">materials</span>지원 자료
        </h2>
        <p className="muted">선택한 JD 면접에 공통으로 사용할 텍스트</p>
        <label>
          이력서 원문 파일 첨부 (TXT·Markdown)
          <input
            type="file"
            accept=".txt,.md,.markdown,text/plain,text/markdown"
            aria-label="이력서 원문 파일 첨부"
            onChange={(event) => {
              void attachResume(event.currentTarget.files?.[0]);
              event.currentTarget.value = "";
            }}
          />
        </label>
        {fileError && <p role="alert">{fileError}</p>}
        <textarea
          aria-label="지원 자료 텍스트"
          value={materials}
          onChange={(event) => {
            ++fileGeneration.current;
            setMaterials(event.target.value);
          }}
          placeholder="이력서·포트폴리오 원문을 붙여넣거나 텍스트 파일로 첨부하세요."
        />
        <small className="muted">
          {onStart
            ? "면접을 시작하면 선택한 JD와 함께 서버에 전달됩니다."
            : "입력은 메모리에만 유지되며 서버에 전송하지 않습니다."}
        </small>
      </section>
      <section className="panel queue" aria-label="진행 순서">
        <h2>
          <span className="zone">queue</span>진행 순서
        </h2>
        <p className="eyebrow">{selected.length}개의 독립된 면접 준비</p>
        <ol className="queue-list" aria-label="선택한 JD 순서">
          {selected.map((id) => {
            const profile = profiles.find((item) => item.profile_id === id);
            return <li key={id}>{profile && label(profile)}</li>;
          })}
        </ol>
        {detailStatus === "loading" && <p role="status">상세를 불러오는 중…</p>}
        {detailStatus === "error" && (
          <div>
            <p role="alert">{detailError}</p>
            <button
              disabled={locked}
              onClick={() => {
                if (detailTarget.current) void loadDetail(detailTarget.current);
              }}
            >
              상세 다시 시도
            </button>
          </div>
        )}
        {detail && (
          <section className="profile-detail" aria-label="JD 상세">
            <h3>
              {detail.job.company ?? "회사 미기재"} · {detail.job.title ?? "직무명 미기재"}
            </h3>
            <p>
              {detail.source.url ? (
                <a href={detail.source.url} target="_blank" rel="noreferrer">
                  JD 출처
                </a>
              ) : (
                "출처 URL 미기재"
              )}
            </p>
            <p>확인일 · {detail.source.accessed_on}</p>
            <p>가상 면접관 · {detail.persona.role}</p>
            <p>{detail.persona.objective}</p>
            <p className="muted">{detail.disclaimer}</p>
          </section>
        )}
        <p className="muted">
          {onStart
            ? "선택한 JD마다 독립된 면접을 진행합니다."
            : "JD만 반영한 PoC · 질문·페르소나·시계는 합성 예시"}
        </p>
        <button
          className="primary"
          disabled={locked || !first || (!!onStart && !materials.trim())}
          onClick={() => {
            if (locked || !first) return;
            if (onStart)
              onStart(
                selected
                  .map((id) => profiles.find((profile) => profile.profile_id === id)!)
                  .filter(Boolean),
                materials,
              );
            else onPreview?.(first);
          }}
        >
          {onStart ? "면접 준비하기" : "면접 미리보기"} <span>→</span>
        </button>
      </section>
    </main>
  );
}
