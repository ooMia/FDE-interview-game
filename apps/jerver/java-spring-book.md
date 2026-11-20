# Java/Spring (Spring Boot 4.1.2) MVC 실전 테스트 아키텍처 교재: OrderHub 프로젝트 최적 구현 가이드

## 학습 목표 (Learning Objectives)

이 교재는 단순한 이론 요약을 넘어, **Java / Spring Boot 4.1.2 MVC** 아키텍처 기반의 가상 프로젝트 **`OrderHub` (회원·주문·알림 통합 MVC 서비스)**를 설계하고 본문의 모든 테스트 기법을 실전 코드로 구현하는 학습서입니다.

1. **테스트 피라미드와 MVC 계층별 전략 수립**: 단위 테스트(70~80%), 통합 테스트(15~20%), E2E 테스트(5~10%)의 황금 비율과 FIRST 원칙을 이해하고, Spring MVC의 `Controller` - `Service` - `Repository` 각 계층에 맞는 최적의 테스트 유형을 선택할 수 있습니다 .
2. **Mockito와 슬라이스 테스트(`@WebMvcTest`, `@DataJpaTest`) 마스터**: 외부 의존성을 완벽히 격리하는 단위 테스트(JUnit 5 + Mockito, `ArgumentCaptor`, `thenAnswer`, `BDDMockito`)와 필요한 MVC 빈만 로드하는 컴포넌트(슬라이스) 테스트 및 프로필 분리 전략(`@ActiveProfiles`, `@TestConfiguration`)을 구현할 수 있습니다 .
3. **고성능 통합·E2E·계약(Contract) 테스트 아키텍처 구축**: `BaseIntegrationTest`를 통한 컨텍스트 캐싱 최적화, `Testcontainers`(PostgreSQL)와 `WireMock`/`MockWebServer`를 결합한 인바운드·아웃바운드 통합 및 E2E 테스트, 그리고 `Pact` 기반의 소비자 주도 계약 테스트(CDC)를 CI/CD 파이프라인에 맞게 설계할 수 있습니다 .

```mermaid
graph TD
    subgraph OrderHub_MVC["OrderHub (Spring Boot 4.1.2 MVC 프로젝트)"]
        C["UserController / OrderController<br/>(@WebMvcTest + MockMvc)"]
        S["UserService / PaymentService<br/>(JUnit 5 + Mockito / BDDMockito)"]
        R["UserRepository<br/>(@DataJpaTest / Testcontainers)"]
    end
    subgraph Full_Verification["시스템 통합 & 외부 연동 검증"]
        IT["통합 & E2E 테스트<br/>(@SpringBootTest + Testcontainers + WireMock)"]
        CT["MSA 계약 테스트<br/>(Pact Consumer & Provider)"]
    end
    C --> S
    S --> R
    S --> IT
    C --> CT
```

---

## 임시 프로젝트 컨셉 소개: `OrderHub` (Spring Boot 4.1.2 MVC)

우리의 실습 무대는 전자상거래 핵심 도메인을 담당하는 **`OrderHub` MVC 애플리케이션**입니다. 아키텍처는 표준 Spring Web MVC 계층 구조를 따르며, 본문의 예제를 하나의 일관된 도메인으로 통합했습니다 .

- **Presentation 계층 (`Controller`)**: 클라이언트로부터 `POST /api/users`, `POST /api/register`, `GET /api/users/{id}`, `GET /api/users/profile` 등의 인바운드 HTTP 요청을 받고 JSON 응답과 상태 코드(`201 Created`, `200 OK`, `401 Unauthorized`)를 반환합니다 .
- **Business Logic 계층 (`Service`)**: `UserService`와 `PaymentService`가 회원 조회·생성·삭제, 가입 환영 이메일 발송(`EmailService`), 외부 결제 승인 호출 등 핵심 비즈니스 규칙을 수행합니다 .
- **Persistence 계층 (`Repository`)**: `UserRepository`가 Spring Data JPA를 통해 PostgreSQL(운영/통합) 또는 H2(슬라이스) 데이터베이스와 통신합니다 .
- **External Integration (`Outbound & MSA`)**: 외부 이메일 서버(`/send-email`), 외부 결제 게이트웨이(`/api/payments`), 그리고 마이크로서비스 파트너인 `order-service`(Consumer)와 `user-service`(Provider) 간의 통신을 담당합니다 .

---

## 단원 1: 테스트 피라미드 설계와 Service 계층 단위 테스트 (Unit Testing)

### 1.1 테스트 피라미드와 MVC 계층별 테스트 매핑

소프트웨어 테스트는 모든 상황에 똑같이 적용되는 단일 활동이 아닙니다 . 마치 **자동차를 만들 때 엔진 부품 하나하나를 먼저 작업대에서 수천 번 점검(단위 테스트)하고, 엔진과 변속기를 결합해 회전시켜 본 뒤(통합 테스트), 마지막에 완성된 차량으로 도로 주행(E2E 테스트)을 나가는 것**과 같습니다. 만약 부품 결함을 도로 주행에서만 찾으려 한다면 비용과 시간이 엄청나게 낭비될 것입니다 .

효율적이고 유지보수하기 좋은 테스트 전략을 세우려면 **테스트 피라미드(Test Pyramid)** 원칙에 따라 속도, 신뢰성, 커버리지의 균형을 맞춰야 합니다 . 황금 법칙은 빠르고 저렴한 단위 테스트를 가장 많이 작성하고, 통합 테스트는 적당히, 느리고 비싼 엔드투엔드(E2E) 테스트는 소수만 유지하는 것입니다 . 구체적인 권장 비율은 **단위 테스트 70~80%**(빠르고 격리되며 엣지 케이스 검증), **통합 테스트 15~20%**(계층 간 정합성 검증), **E2E 테스트 5~10%**(실제 의존성과 전체 워크플로우 검증)입니다 .

Spring Boot 4.1.2 MVC 프로젝트인 `OrderHub`에서는 이 테스트 유형들을 각 목적에 맞게 배치합니다 . 또한 모든 단위 테스트는 **FIRST 원칙**—**F**ast(빠른 실행), **I**solated(DB/네트워크 의존성 없음), **R**epeatable(언제 실행해도 동일한 결과), **S**elf-validating(콘솔 출력이 아닌 Assertion으로 자동 판별), **T**imely(실제 코드 작성 시점에 맞춰 즉시 작성)—을 엄격히 준수해야 합니다 .

<!--prettier-ignore-->
| 테스트 유형                        | 권장 비중 / 위치           | 핵심 목적 및 적용 시점                                                                                                    | `OrderHub` MVC 적용 대상                                                      |
| :--------------------------------- | :------------------------- | :------------------------------------------------------------------------------------------------------------------------ | :---------------------------------------------------------------------------- |
| **단위 테스트 (Unit Test)**        | **70~80%** (피라미드 하단) | 외부 의존성(DB, 웹, 파일) 없이 비즈니스 로직, 알고리즘, 유틸리티를 완벽히 격리하여 빠르게 검증                            | `UserService`의 회원 조회/생성/예외 처리 로직 (JUnit 5 + Mockito)             |
| **컴포넌트(슬라이스) 테스트**      | 중하단 브릿지              | 전체 앱을 띄우지 않고 특정 Spring 계층(슬라이스)만 로드하여 통합 테스트보다 빠르게 계층 경계와 직렬화를 검증              | `UserController`(`@WebMvcTest`), `UserRepository`(`@DataJpaTest`)             |
| **통합 테스트 (Integration Test)** | **15~20%** (피라미드 중단) | 여러 애플리케이션 컴포넌트, 실제 데이터베이스 연산, 내부/외부 서비스 통신이 함께 올바르게 작동하는지 검증                 | `Controller ↔ Service ↔ Repo ↔ PostgreSQL(Testcontainers)` 및 `WireMock` 연동 |
| **계약 테스트 (Contract Test)**    | 중단 (MSA 경계)            | 마이크로서비스 환경에서 무거운 E2E 대신 제공자(Provider)와 소비자(Consumer) 간의 API 요청/응답 스키마 호환성을 검증       | `order-service`(소비자) ↔ `user-service`(제공자) 간 Pact 계약 검증            |
| **E2E / 기능 / 스모크 / 보안**     | **5~10%** (피라미드 상단)  | 실제 인프라 환경에서 비즈니스에 치명적인 핵심 사용자 여정(E2E), 배포 직후 상태(Smoke), 권한 제어(Security) 등을 최종 검증 | `POST /api/register` 가입 → DB 저장 → 환영 이메일 발송 전체 플로우            |

### 1.2 JUnit 5 + Mockito 기반 `UserService` 단위 테스트와 AAA 패턴

단위 테스트의 핵심은 데이터베이스, HTTP 클라이언트, 파일 시스템, 서드파티 서비스 같은 모든 외부 의존성을 가짜 객체(Mock 또는 Stub)로 대체하여 테스트가 빠르고 신뢰성 있게 돌도록 만드는 것입니다 . 마치 **영화 촬영을 할 때 실제 우주에 나가지 않고 스튜디오의 그린 스크린(Mock) 앞에서 배우(`UserService`)의 연기만 정확히 촬영하는 것**과 같습니다.

단위 테스트를 작성할 때는 7가지 베스트 프랙티스를 지켜야 합니다: ① 외부 의존성 모킹(Mocking), ② **AAA 패턴(Arrange-Act-Assert)** 준수, ③ 정상 경로(Happy Path)뿐 아니라 `null`, 빈 컬렉션, 경계값, 에러 같은 **엣지 케이스(Edge Cases)** 테스트, ④ 시나리오와 기대 결과를 명확히 드러내는 **서술적인 메서드 이름**(`should<ExpectedBehavior>When<Condition>`), ⑤ 공유 상태를 피하는 **테스트 독립성**, ⑥ 한 번에 하나의 동작만 검증하기, ⑦ 테스트 데이터 빌더(Builder) 활용입니다 .

`OrderHub`의 `UserService`를 테스트할 때, 수동으로 `mock(UserRepository.class)`를 호출해 생성자에 주입하면 별도의 확장 어노테이션이 필요 없습니다 . 하지만 실무 표준처럼 `@Mock`(모의 객체 생성)과 `@InjectMocks`(테스트 대상 클래스 인스턴스를 생성하고 `@Mock` 의존성을 생성자·세터·필드로 자동 주입)를 사용하려면 클래스 상단에 **`@ExtendWith(MockitoExtension.class)`**를 선언해야 합니다 . 여기에 여러 입력값(존재하는 회원 ID와 존재하지 않는 ID)을 한 번에 검증하는 **`@ParameterizedTest`와 `@CsvSource`**를 결합하면 보일러플레이트 코드를 획기적으로 줄이고 의도를 명확히 드러낼 수 있습니다 .

```java
// [OrderHub 실전 구현] UserService 및 JUnit 5 + Mockito 단위 테스트
package com.orderhub.user.service;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class) // @Mock 및 @InjectMocks 활성화
class UserServiceUnitTest {

    @Mock
    private UserRepository userRepository; // 외부 DB 의존성을 Mock으로 격리

    @InjectMocks
    private UserService userService; // 테스트 대상(CUT) 생성 및 Mock 자동 주입

    // 1. 표준 AAA 패턴과 서술적 네이밍 (should<ExpectedBehavior>When<Condition>)
    @Test
    void shouldReturnUserNameWhenUserExists() {
        // Arrange (준비)
        when(userRepository.findById(1L)).thenReturn(Optional.of(new User(1L, "Alice")));

        // Act (실행)
        String result = userService.getUserName(1L);

        // Assert (검증)
        assertEquals("Alice", result);
    }

    // 2. 엣지 케이스 검증: 사용자가 없을 때 예외 발생 확인
    @Test
    void shouldThrowExceptionWhenUserDoesNotExist() {
        when(userRepository.findById(99L)).thenReturn(Optional.empty());

        RuntimeException ex = assertThrows(RuntimeException.class, () -> userService.getUserName(99L));
        assertEquals("User not found", ex.getMessage());
    }

    // 3. @ParameterizedTest + @CsvSource를 활용한 다중 입력 통합 검증
    @ParameterizedTest
    @CsvSource({
        "1, Alice",    // 존재하는 회원 1
        "2, Bob",      // 존재하는 회원 2
        "3, Unknown"   // 존재하지 않는 회원 (Fallback 반환 시나리오)
    })
    void shouldReturnUserNameOrUnknownBasedOnExistence(Long id, String expectedName) {
        // Arrange
        if (!expectedName.equals("Unknown")) {
            when(userRepository.findById(id)).thenReturn(Optional.of(new User(id, expectedName)));
        } else {
            when(userRepository.findById(id)).thenReturn(Optional.empty());
        }

        // Act
        String result = userService.getUserNameOrDefault(id);

        // Assert
        assertEquals(expectedName, result);
    }

    // 4. Mock 상호작용(Interaction) 횟수 검증
    @Test
    void shouldDeleteUser() {
        userService.deleteUser(1L);
        verify(userRepository, times(1)).deleteById(1L);
    }
}
```

위 코드에서 보듯 `@InjectMocks`를 사용하면 `new UserService(userRepository)`를 직접 호출할 필요가 없어 코드가 간결해지고 어떤 클래스가 테스트 대상인지 한눈에 드러납니다 . 또한 `deleteUser(1L)`처럼 반환값이 없는 작업도 `verify(userRepository, times(1)).deleteById(1L)`를 통해 리포지토리와 정확히 1회 상호작용했는지 검증할 수 있습니다 .

### 1.3 고급 Mockito 기법 (`ArgumentCaptor`, `Answer`, `Void`, `BDDMockito`)과 생명주기 제어

실제 비즈니스 로직은 단순히 고정된 값을 반환하는 것보다 훨씬 정교합니다. 예를 들어 `createUser(String name)` 메서드가 내부에서 `new User(null, name)` 객체를 만들어 `repo.save(user)`에 넘기고 아무것도 반환하지(`void`) 않는다면 어떻게 검증할까요 ? 단순히 `save()`가 호출되었는지만 확인하는 것을 넘어, **택배가 발송될 때 택배 상자 안의 내용물을 엑스레이로 찍어 확인하듯** 실제로 전달된 `User` 객체의 필드값을 낚아채어 검사하는 도구가 바로 **`ArgumentCaptor`**입니다 .

또한 스텁(Stub)된 메서드가 입력값에 따라 동적으로 동작해야 할 때는 고정값을 반환하는 `thenReturn()` 대신 **`thenAnswer()`**를 사용합니다 . `thenAnswer()`를 쓰면 DB가 저장 시점에 ID(`101L`)를 자동 할당하는 동작을 흉내 내거나, ID가 `0`일 때 `IllegalArgumentException("Invalid ID")`을 던지도록 동적 로직을 구현할 수 있습니다 . 반환값이 없는 `void` 메서드는 `when(...).thenReturn(...)`을 쓸 수 없으므로 정상 통과를 명시하는 **`doNothing()`**, 예외 처리 로직을 시험하는 **`doThrow()`**, 로깅이나 카운터 등 부수 효과를 넣는 **`doAnswer()`**를 사용하며, 이를 **BDD(Behavior-Driven Development)** 스타일인 **`BDDMockito`(`given`, `willAnswer`, `then().should()`)**로 작성하면 Given-When-Then 구조가 한층 더 명확해집니다 .

```mermaid
sequenceDiagram
    participant T as Test (BDDMockito)
    participant S as UserService
    participant R as UserRepository (@Mock)
    participant E as EmailService (@Mock)

    Note over T,E: Given (준비: willAnswer로 DB ID 할당 모사 & Captor 준비)
    T->>R: given(repo.save(any())).willAnswer(ID=101L 할당)
    Note over T,E: When (실행: 회원 가입 비즈니스 로직 호출)
    T->>S: service.register("Alice", "alice@example.com")
    S->>R: repo.save(new User(null, "Alice", ...))
    R-->>S: User(101L, "Alice", ...)
    S->>E: emailService.sendWelcomeEmail("alice@example.com")
    S-->>T: saved User(101L)
    Note over T,E: Then (검증: ArgumentCaptor & then().should())
    T->>R: then(repo).should().save(captor.capture())
    T->>E: then(email).should().sendWelcomeEmail(...)
```

아래 코드는 `OrderHub`의 회원 가입 및 알림 발송 로직에 `ArgumentCaptor`, 동적 `Answer`, `doThrow`, `BDDMockito`, 그리고 테스트 인스턴스 생명주기를 제어하는 **`@TestInstance(TestInstance.Lifecycle.PER_CLASS)`**를 통합 적용한 사례입니다 .

```java
// [OrderHub 실전 구현] 고급 Mockito(Captor, Answer, BDDMockito) 및 @TestInstance 제어
package com.orderhub.user.service;

import org.junit.jupiter.api.*;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.BDDMockito.*;
import static org.mockito.Mockito.*;

// 기본 PER_METHOD 대신 클래스당 단일 인스턴스만 생성 (무거운 초기화 최적화 및 non-static @BeforeAll 허용)
@TestInstance(TestInstance.Lifecycle.PER_CLASS)
@ExtendWith(MockitoExtension.class)
class UserRegistrationAdvancedUnitTest {

    @Mock
    private UserRepository repo;

    @Mock
    private EmailService emailService;

    @InjectMocks
    private UserService service;

    @BeforeAll
    void setUpAll() {
        // PER_CLASS 덕분에 static 키워드 없이 클래스 전체 초기화를 1회만 수행 가능
        System.out.println("OrderHub 단위 테스트 스위트 초기화 (1회 실행)");
    }

    // 1. ArgumentCaptor: void createUser 내부에서 생성되어 repo.save()로 넘어간 객체의 필드 검증
    @Test
    void shouldCaptureUserPassedToRepository() {
        ArgumentCaptor<User> captor = ArgumentCaptor.forClass(User.class);

        service.createUser("Alice");

        verify(repo).save(captor.capture());
        assertEquals("Alice", captor.getValue().getName());
    }

    // 2. thenAnswer: 입력 인자(argument)에 따라 동적 결과 반환 및 특정 입력 예외 발생
    @Test
    void shouldSimulateDynamicDatabaseLookupWithAnswer() {
        when(repo.findById(anyLong())).thenAnswer(invocation -> {
            Long id = invocation.getArgument(0);
            if (id == 0L) throw new IllegalArgumentException("Invalid ID");
            return Optional.of(new User(id, "User" + id));
        });

        assertEquals("User7", service.getUserName(7L));
        assertThrows(IllegalArgumentException.class, () -> service.getUserName(0L));
    }

    // 3. BDDMockito (given / willAnswer / then) + DB ID 자동 채번 시뮬레이션
    @Test
    void shouldRegisterUserAndSendEmailInBddStyle() {
        // Given: save() 호출 시 인자로 넘어온 User에 ID 101L을 부여해 반환
        given(repo.save(any(User.class))).willAnswer(inv -> {
            User u = inv.getArgument(0);
            u.setId(101L); // DB Auto-Increment 모사
            return u;
        });

        // When
        User saved = service.register("Alice", "alice@example.com");

        // Then
        then(repo).should().save(any(User.class));
        then(emailService).should().sendWelcomeEmail("alice@example.com");
        assertEquals(101L, saved.getId());
        assertEquals("Alice", saved.getName());
    }

    // 4. Void 메서드 예외 처리 검증 (doNothing / doThrow)
    @Test
    void shouldHandleEmailFailureWithDoThrow() {
        doThrow(new RuntimeException("SMTP error"))
            .when(emailService).sendWelcomeEmail(anyString());

        assertThrows(RuntimeException.class, () -> service.register("Bob", "bob@example.com"));
    }
}
```

참고로 JUnit 5는 `junit.jupiter.execution.parallel.enabled=true` 설정을 통해 병렬 테스트 실행을 지원합니다 . 병렬 실행이나 `@TestInstance(PER_CLASS)`를 사용할 때는 테스트 간에 가변 공유 상태(shared mutable state)가 남아 **테스트 오염(test pollution)**이나 간헐적 실패(flaky tests)가 발생하지 않도록 무상태(Stateless) 설계 또는 명확한 정리(teardown) 로직과 불변 테스트 데이터를 함께 사용해야 합니다 .

### 단원 1 이해도 점검 퀴즈

테스트 피라미드(Test Pyramid) 원칙에 따라OrderHub 프로젝트의 테스트 스위트를 설계할 때, 권장되는 테스트 유형별 비율로 가장 적절한 것은 무엇입니까?

1. 단위 테스트 70~80%, 통합 테스트 15~20%, E2E 테스트 5~10%
2. 단위 테스트 50%, 통합 테스트 30%, E2E 테스트 20%
3. 단위 테스트 20%, 통합 테스트 50%, E2E 테스트 30%
4. 단위 테스트 10%, 통합 테스트 20%, E2E 테스트 70%

**A.** 1

테스트 피라미드의 황금 법칙은 빠르고 격리된 단위 테스트를 70~80%로 가장 많이 배치하고, 계층 간 정합성을 보는 통합 테스트를 15~20%, 느리고 비용이 큰 E2E 테스트를 5~10%로 유지하는 것입니다.

UserService의 void createUser(String name) 메서드가 내부에서 User 인스턴스를 생성해 UserRepository.save()에 전달할 때, 전달된 User 객체의 name 필드값을 정밀하게 검증하기 위해 사용해야 하는 Mockito 도구는 무엇입니까?

1. @InjectMocks와 thenReturn()
2. @ParameterizedTest와 @CsvSource
3. ArgumentCaptor와 verify()
4. doNothing()과 @TestInstance(PER_CLASS)

**A.** 3

반환값이 없는 메서드가 내부에서 생성해 Mock 메서드에 넘긴 인자(Argument)의 실제 속성값을 포착하여 세밀하게 단언(assert)하려면 ArgumentCaptor를 사용해야 합니다.

JUnit 5에서 @TestInstance(TestInstance.Lifecycle.PER_CLASS)를 선언하면 각 테스트 메서드마다 새로운 테스트 클래스 인스턴스가 생성되므로 @BeforeAll 메서드를 반드시 static으로 선언해야 한다.

**A.** X

PER_CLASS를 사용하면 모든 테스트 메서드에 대해 단 하나의 테스트 클래스 인스턴스만 생성되며, 따라서 @BeforeAll과 @AfterAll 메서드를 static 없이(non-static) 선언할 수 있습니다.

---

## 단원 2: Spring MVC 컴포넌트(슬라이스) 테스트와 테스트 프로필 격리

### 2.1 슬라이스 테스트 아노테이션과 MVC 계층 경계 검증 (`@WebMvcTest`, `@DataJpaTest`)

단위 테스트로 `UserService`의 내부 로직을 검증했다면, 이제 Spring 프레임워크가 관리하는 컴포넌트들이 각 계층의 경계(Layer Boundaries)에서 제대로 동작하는지 확인할 차례입니다 . 이를 **컴포넌트 테스트(Component Testing)** 또는 **슬라이스 테스트(Slice Testing)**라고 부릅니다 .

비유하자면, `@SpringBootTest`가 **건물 전체의 전기·수도·냉난방을 모두 켜고 점검하는 것**이라면, 슬라이스 테스트는 **주방 조리대(`@WebMvcTest`)나 지하 물탱크실(`@DataJpaTest`)의 차단기만 딱 올려서 해당 구역만 초고속으로 점검하는 것**입니다 . 전체 애플리케이션 컨텍스트를 매번 띄우지 않고 해당 계층과 관련된 빈(Bean)만 부분 로드하므로 실행 속도가 훨씬 빠르면서도, 요청/응답 매핑, 유효성 검사, 예외 처리, JSON 직렬화/역직렬화(`ObjectMapper`), 실제 JPA 쿼리 매핑 등 중요한 통합 지점을 정확히 검증할 수 있습니다 .

```mermaid
graph LR
    subgraph Web_Slice["@WebMvcTest 슬라이스 (웹 계층만 로드)"]
        M["MockMvc"] --> UC["UserController"]
        OM["ObjectMapper"] -.-> M
    end
    subgraph Mock_Boundary["슬라이스 외부 의존성 격리"]
        US["UserService<br/>(MockBean / Test Bean)"]
    end
    subgraph Data_Slice["@DataJpaTest 슬라이스 (영속성 계층만 로드)"]
        UR["UserRepository"] --> H2[("In-Memory DB (H2)")]
    end
    UC --> US
```

Spring Boot가 제공하는 핵심 슬라이스 어노테이션의 역할과 의존성 격리 방식은 아래 표와 같습니다 .

<!--prettier-ignore-->
| 슬라이스 / 테스트 어노테이션 | 로드되는 Spring 컨텍스트 범위                                                    | 주요 검증 대상 및 특징                                                                                | 협력 객체(Collaborators) 처리                                                         |
| :--------------------------- | :------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------ |
| **`@WebMvcTest`**            | 컨트롤러 및 MVC 관련 빈(`MockMvc`, `ObjectMapper`, 필터, 컨버터 등)만 자동 설정  | HTTP 요청 라우팅, 상태 코드(`201 Created`), JSON 요청/응답 직렬화(`jsonPath`), 입력 검증 및 에러 응답 | 슬라이스에 포함되지 않는 `UserService` 등은 `@MockBean`(Spring 관리 빈 모킹)으로 격리 |
| **`@DataJpaTest`**           | JPA 리포지토리, 엔티티 매니저 및 인메모리 DB(H2)만 자동 설정                     | 엔티티 매핑, CRUD 저장/조회(`save`, `findById`), 쿼리 정합성 및 기본 트랜잭션 롤백                    | 서비스나 컨트롤러 빈을 로드하지 않고 오직 DB 영속성 계층만 집중 검증                  |
| **`@RestClientTest`**        | `WebClient`, `RestTemplate`/`RestClient` 등 외부 호출용 REST 클라이언트 슬라이스 | 아웃바운드 HTTP 클라이언트의 요청 생성 및 응답 파싱 로직 검증                                         | 모의 서버를 통해 외부 응답 스텁 처리                                                  |
| **`@JsonTest`**              | Jackson `ObjectMapper` 등 JSON 직렬화/역직렬화 관련 빈만 로드                    | 복잡한 DTO와 엔티티의 JSON 필드 매핑, 커스텀 직렬화 검증                                              | 웹 서버나 DB 없이 순수 JSON 변환만 초고속 검증                                        |
| **`@SpringBootTest`**        | 애플리케이션 전체 컨텍스트(모든 빈) 로드                                         | 컴포넌트 간 전체 통합 및 E2E 검증 (무거우므로 꼭 필요한 곳에만 선별 사용)                             | 내부 컴포넌트는 실제 빈 사용, 외부 서드파티만 Test Double로 격리                      |

`OrderHub` 프로젝트의 `UserController`와 `UserRepository`에 대한 슬라이스 테스트 최적 구현 코드를 살펴보겠습니다 . (참고: 본문에서는 Spring 관리 빈 모킹에 `@MockBean`을 사용하며 , Spring Boot 3.4+ 및 4.1.2 환경에서는 동일한 역할의 `@MockitoBean`도 함께 활용될 수 있으나 본문의 핵심 원리인 "Spring 컨텍스트 내의 협력 빈을 Mock으로 교체"하는 개념은 완전히 동일합니다.)

```java
// [OrderHub 실전 구현 1] @WebMvcTest를 이용한 UserController 웹 슬라이스 테스트
package com.orderhub.user.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.orderhub.user.dto.CreateUserRequest;
import com.orderhub.user.dto.UserResponse;
import com.orderhub.user.service.UserService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(UserController.class) // UserController와 MVC 관련 빈만 선택적으로 로드
class UserControllerSliceTest {

    @Autowired
    private MockMvc mockMvc; // 실제 서블릿 컨테이너 없이 MVC 디스패칭을 검증

    @MockBean
    private UserService userService; // 웹 슬라이스 밖의 Service 빈은 MockBean으로 격리

    @Autowired
    private ObjectMapper objectMapper; // DTO <-> JSON 직렬화 검증용

    @Test
    void shouldCreateUserAndReturnCreated() throws Exception {
        // Arrange
        CreateUserRequest request = new CreateUserRequest("john@example.com", "John Doe");
        UserResponse response = new UserResponse(1L, "john@example.com", "John Doe");

        when(userService.createUser(any(CreateUserRequest.class))).thenReturn(response);

        // Act & Assert: HTTP POST 요청 전송, 201 상태 코드 및 JSON 응답 페이로드 검증
        mockMvc.perform(post("/api/users")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.id").value(1))
                .andExpect(jsonPath("$.email").value("john@example.com"))
                .andExpect(jsonPath("$.name").value("John Doe"));

        verify(userService).createUser(any(CreateUserRequest.class));
    }
}
```

```java
// [OrderHub 실전 구현 2] @DataJpaTest를 이용한 UserRepository 영속성 슬라이스 테스트
package com.orderhub.user.repository;

import com.orderhub.user.domain.User;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.orm.jpa.DataJpaTest;

import static org.junit.jupiter.api.Assertions.assertTrue;

@DataJpaTest // JPA 컴포넌트와 H2 인메모리 DB만 로드하고 각 테스트 후 자동 롤백
class UserRepositorySliceTest {

    @Autowired
    private UserRepository userRepository;

    @Test
    void shouldSaveAndFindUser() {
        User user = userRepository.save(new User(null, "Alice"));
        assertTrue(userRepository.findById(user.getId()).isPresent());
    }
}
```

### 2.2 테스트 프로필 분리(`@ActiveProfiles`)와 테스트 전용 설정(`@TestConfiguration`)

실무에서 테스트를 실행할 때 가장 위험한 사고 중 하나는 **테스트 코드가 운영 데이터베이스에 연결하거나 실제 외부 결제·이메일 API를 호출해 버리는 것**입니다 . 이를 방지하려면 Spring Profile을 사용해 테스트 설정과 운영 설정을 엄격히 격리해야 합니다 .

Spring Boot는 `src/main/resources`와 `src/test/resources` 폴더에서 설정 파일을 자동으로 찾습니다 . 기본적으로 Spring Boot는 항상 `application.yml`을 먼저 로드한 뒤 프로필별 파일(예: `application-local.yml`)의 설정을 덮어씁니다(override) . 하지만 `src/test/resources/application-test.yml`에 테스트 전용 설정(H2 인메모리 DB, `ddl-auto: create-drop`, 디버그 로깅, 캐시 및 액추에이터 엔드포인트 비활성화, 외부 API 로컬 Mock URL 지정)을 작성하고 테스트 클래스에 **`@ActiveProfiles("test")`**를 선언하면, 운영 설정과의 간섭 없이 안전하게 테스트 전용 환경만 구성할 수 있습니다 .

```yaml
# [OrderHub 실전 구현] src/test/resources/application-test.yml
spring:
  datasource:
    url: jdbc:h2:mem:testdb
    driverClassName: org.h2.Driver
    username: sa
    password:
  jpa:
    hibernate:
      ddl-auto: create-drop
    show-sql: true
  logging:
    level:
      org.springframework.web: DEBUG
      com.orderhub: DEBUG

app:
  cache:
    enabled: false
  external-api:
    base-url: http://localhost:8080/mock

# 테스트에서 불필요한 Actuator 엔드포인트 비활성화
management:
  endpoints:
    enabled-by-default: false
```

나아가 테스트에서만 사용할 더미(Dummy) 또는 Mock 빈(예: `EmailService`)을 등록하는 방법은 범위에 따라 두 가지로 나뉩니다 .

1. **여러 테스트 클래스에서 공유할 때 (`@Configuration` + `@Profile("test")`)**: `src/test` 패키지 아래에 `TestConfig` 클래스를 만들고 `@Profile("test")`를 붙입니다 . 이는 `@ActiveProfiles("test")`가 켜졌을 때만 로드되거나 `@Import(TestConfig.class)`로 명시적으로 가져와 사용할 수 있어 운영 빈과 깔끔하게 분리됩니다 .
2. **특정 테스트 클래스 내부에서만 한정(Inline)할 때 (`@TestConfiguration`)**: 테스트 클래스 내부에 `static class Config`를 만들고 `@TestConfiguration`을 붙이면, 해당 테스트 클래스 범위에만 국한된 커스텀 테스트 빈을 정의할 수 있습니다 .

```java
// [OrderHub 실전 구현] @Profile("test") 공유 설정 vs @TestConfiguration 인라인 설정
package com.orderhub.config;

import com.orderhub.notification.EmailService;
import org.mockito.Mockito;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.*;

// 방법 A: src/test 패키지에 독립된 설정 클래스로 작성 (@ActiveProfiles("test") 활성화 시 로드)
@Configuration
@Profile("test")
public class TestConfig {
    @Bean
    public EmailService emailService() {
        return Mockito.mock(EmailService.class); // 운영 SMTP 대신 테스트용 Mock 빈 제공
    }
}

// 방법 B: 특정 테스트 클래스 내부에만 국한된 인라인 빈 정의 (@TestConfiguration)
@WebMvcTest(UserController.class)
class UserControllerInlineConfigTest {

    @TestConfiguration
    static class InlineConfig {
        @Bean
        public EmailService emailService() {
            return Mockito.mock(EmailService.class); // 이 테스트 클래스에만 스코프가 한정됨
        }
    }
}
```

### 단원 2 이해도 점검 퀴즈

OrderHub의 UserController가 HTTP POST 요청을 받아 JSON 직렬화/역직렬화 및 201 Created 상태 코드를 올바르게 반환하는지 가장 빠르고 격리된 상태로 테스트하려고 합니다. 가장 적합한 어노테이션 조합은 무엇입니까?

1. @SpringBootTest와 @Autowired UserRepository
2. @WebMvcTest(UserController.class)와 @MockBean UserService
3. @DataJpaTest와 @Autowired MockMvc
4. @ExtendWith(MockitoExtension.class)와 @RestClientTest

**A.** 2

컨트롤러 계층을 테스트할 때는 전체 컨텍스트를 띄우는 @SpringBootTest 대신 MVC 관련 빈과 MockMvc만 자동 설정하는 @WebMvcTest를 사용하고, 협력 객체인 UserService는 @MockBean으로 모킹하는 것이 가장 빠르고 정확합니다.

Spring Boot 테스트에서 프로필과 테스트 전용 설정 클래스를 운용하는 방법으로 옳지 않은 것은 무엇입니까?

1. src/test/resources/application-test.yml에 H2 DB와 외부 API Mock URL을 설정하고 @ActiveProfiles("test")로 활성화한다.
2. @Configuration과 @Profile("test")가 붙은 TestConfig 클래스를 src/test 패키지에 두면 운영 빈과 섞이지 않는다.
3. 특정 테스트 클래스 하나에만 국한된 인라인 테스트 빈을 정의할 때는 내부 static 클래스에 @TestConfiguration을 사용한다.
4. @WebMvcTest를 사용할 때는 @Import나 @TestConfiguration으로 커스텀 빈을 추가할 수 없으므로 반드시 @SpringBootTest로 전환해야 한다.

**A.** 4

@WebMvcTest 같은 슬라이스 테스트에서도 @Import(TestConfig.class)를 통해 외부 테스트 설정 클래스를 가져오거나 내부 @TestConfiguration을 선언하여 테스트 전용 빈을 주입받을 수 있습니다.

---

## 단원 3: 고성능 통합 테스트(Integration Testing) — 컨텍스트 캐싱, Testcontainers, WireMock

### 3.1 통합 테스트의 존재 이유와 컨텍스트 재사용(`BaseIntegrationTest`) 최적화

단위 테스트가 각 부품의 로직을 검증한다면, **통합 테스트(Integration Testing)**는 `Controller ↔ Service ↔ Repository ↔ DB`에 이르는 여러 계층과 외부 시스템이 실제로 함께 맞물려 돌아가는지 검증합니다 . 통합 테스트가 반드시 필요한 이유는 세 가지입니다: ① 계층 간 데이터 흐름의 간극을 메우고(Bridging the Gap), ② 단위 테스트가 절대 잡지 못하는 **빈 설정 오류, 직렬화 문제, 그리고 H2와 실제 PostgreSQL 간의 DB 방언·동작 차이(H2 ≠ Postgres!) 같은 환경 격차(Environment Gaps)**를 잡아내며, ③ 모든 Pull Request마다 실행되어 깨진 빌드가 병합되는 것을 막는 **CI/CD 게이트키퍼** 역할을 하기 때문입니다 .

통합 테스트에서 사용하는 `@SpringBootTest`는 애플리케이션의 전체 `ApplicationContext`(모든 빈, 설정, 필터, 인터셉터, DB 커넥션 등)를 로드하고 내장 컨테이너(Tomcat 등)를 띄웁니다 . 문제는 이 **컨텍스트 시작(startup) 과정이 통합 테스트에서 가장 느린 병목 구간**이라는 점입니다 .

이를 해결하기 위해 Spring TestContext 프레임워크는 기본적으로 **테스트 클래스 간에 애플리케이션 컨텍스트를 캐싱(Context Caching)하여 재사용**합니다 . 마치 **매번 컴퓨터를 재부팅하지 않고 절전 모드에서 바로 깨워 다음 작업을 이어가는 것**과 같습니다. 하지만 각 테스트 클래스마다 프로필(`@ActiveProfiles`), 모의 빈 구성, 설정이 조금씩 다르면 Spring은 캐시를 쓰지 못하고 컨텍스트를 새로 띄웁니다 . 따라서 실무에서는 아래처럼 공통 설정을 담은 추상 부모 클래스 **`BaseIntegrationTest`**를 만들어 상속받게 하고, 컨텍스트 강제 재로드를 유발하는 `@DirtiesContext`는 꼭 필요한 경우가 아니면 피해야 합니다 .

```mermaid
graph TD
    subgraph Context_Cache["Spring TestContext 캐시 (1회만 부팅 후 재사용)"]
        AC["Cached ApplicationContext<br/>(@SpringBootTest + @Testcontainers + activeProfile='integration-test')"]
    end
    B["abstract class BaseIntegrationTest"] --> AC
    U["UserIntegrationTest"] -->|상속 (컨텍스트 재사용)| B
    O["OrderIntegrationTest"] -->|상속 (컨텍스트 재사용)| B
    P["PaymentIntegrationTest"] -->|상속 (컨텍스트 재사용)| B
```

또한 `@SpringBootTest` 안에서도 인바운드(Inbound) HTTP 호출을 테스트할 때 두 가지 선택지가 있습니다 :

- **`MockMvc` 주입 (`@SpringBootTest` + `@AutoConfigureMockMvc`)**: 실제 HTTP 서버 포트를 열지 않고 모의 서블릿 계층을 통해 Spring MVC 디스패칭만 거치므로 더 빠릅니다 .
- **`TestRestTemplate` / `WebTestClient` (`webEnvironment = RANDOM_PORT`)**: 실제 임베디드 서버를 랜덤 포트로 띄워 실제 클라이언트처럼 전체 HTTP 스택을 호출합니다 .

### 3.2 인바운드 vs 아웃바운드 HTTP 검증 (`MockWebServer` vs `WireMock`) 및 Security 테스트

Spring Boot 애플리케이션의 HTTP 통신은 두 방향으로 나뉩니다 .

1. **인바운드(Inbound) HTTP 호출**: 클라이언트가 우리 서비스(`GET /api/users/1`)를 호출하는 방향이며, `MockMvc`(빠른 모의 서버) 또는 `TestRestTemplate`(실제 HTTP 풀스택)으로 검증합니다 .
2. **아웃바운드(Outbound) HTTP 호출**: 우리 서비스가 다른 외부 서비스(예: `OrderHub`가 외부 결제 API `/api/payments`나 주문 서비스를 호출)를 부르는 방향입니다 .

아웃바운드 호출을 테스트할 때 실제 외부 API를 호출하면 네트워크 장애나 요금 부과, 데이터 오염 때문에 테스트가 불안정해집니다 . 이때 우리 서비스는 실제 API를 호출한다고 믿게 만들면서 로컬에서 요청을 가로채 가짜 응답을 돌려주는 도구가 **`MockWebServer`**와 **`WireMock`**입니다 .

<!--prettier-ignore-->
| 비교 항목                     | `MockWebServer` (OkHttp 제공)                                     | `WireMock` ("Supercharged" 버전)                                                                                                                                                                                                |
| :---------------------------- | :---------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **핵심 특징**                 | 가볍고 단순한 정적(Static) HTTP 응답 큐(`enqueue`) 기반 모의 서버 | 정교한 요청 매칭과 동적·상태 기반 시뮬레이션을 지원하는 강력한 HTTP 모의 엔진                                                                                                                                                   |
| **고급 기능 지원**            | 기본 응답 바디/헤더/상태 코드 반환 중심                           | ① URL/헤더/바디/쿼리 파라미터 매칭, ② 입력에 따른 동적 응답, ③ 타임아웃·연결 리셋 등 **장애 주입(Fault Injection)**, ④ 첫 호출은 `pending`, 두 번째는 `success` 같은 **상태 시나리오(Scenarios)**, ⑤ 실제 API 응답 녹화 및 재생 |
| **선택 기준 (Rule of Thumb)** | 단순하고 가벼운 정적 Mock 응답만 필요할 때 사용                   | 현실적인 외부 API 시뮬레이션(요청 매칭, 상태 변화, 네트워크 에러/회복탄력성 테스트)이 필요할 때 사용                                                                                                                            |

여기에 더해 보호된 엔드포인트(`/api/users/profile`)의 인증·인가를 검증하는 **보안 통합 테스트(Testing Security)**에서는 미인증 요청이 `401 Unauthorized`를 받는지, 그리고 `@WithMockUser(roles = "USER")`로 유효한 권한을 부여했을 때 `200 OK`를 받는지 검증합니다 .

```java
// [OrderHub 실전 구현] WireMock을 이용한 아웃바운드 결제 API 통합 테스트 & Security 통합 테스트
package com.orderhub.payment;

import com.github.tomakehurst.wiremock.junit5.WireMockExtension;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.RegisterExtension;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

import static com.github.tomakehurst.wiremock.client.WireMock.*;
import static com.github.tomakehurst.wiremock.core.WireMockConfiguration.wireMockConfig;
import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest
class PaymentServiceWireMockIntegrationTest {

    @RegisterExtension
    static WireMockExtension wireMock = WireMockExtension.newInstance()
            .options(wireMockConfig().port(8089))
            .build();

    @Autowired
    private PaymentService paymentService;

    @Test
    void shouldProcessPaymentSuccessfully() {
        // Given: 외부 결제 게이트웨이(/api/payments) 응답을 WireMock으로 스텁
        wireMock.stubFor(post(urlEqualTo("/api/payments"))
            .willReturn(aResponse()
                .withStatus(200)
                .withHeader("Content-Type", "application/json")
                .withBody("{"transactionId":"123","status":"approved"}")));

        // When: OrderHub의 PaymentService는 실제 외부 API를 호출한다고 생각함
        PaymentResult result = paymentService.processPayment(100.0);

        // Then
        assertThat(result.isSuccessful()).isTrue();
        assertThat(result.getTransactionId()).isEqualTo("123");
    }
}
```

### 3.3 `Testcontainers`를 활용한 실제 PostgreSQL 데이터베이스 통합 테스트

H2 같은 인메모리 DB는 빠르지만 운영 환경의 실제 데이터베이스(PostgreSQL, MySQL 등)와 100% 동일하게 동작하지 않습니다 . 예를 들어 PostgreSQL 고유 JSONB 연산이나 트랜잭션 격리 수준, 제약 조건에서 발생하는 버그는 H2에서는 그냥 통과해 버릴 수 있습니다 .

**`Testcontainers`**는 JUnit 5 테스트 실행 전에 Docker 컨테이너를 이용해 실제 서비스(PostgreSQL, Kafka, Redis 등)의 임시 인스턴스를 띄우고, 테스트가 끝나면 자동으로 컨테이너를 내려주는 라이브러리입니다 .

- **장점(Sweet Spot)**: 너무 가짜여서 운영 버그 위험이 있는 Mock/인메모리 DB와, 너무 무겁고 깨지기 쉬운 전체 인프라 E2E 사이의 **가장 완벽한 균형점(속도, 현실성, 유지보수성)**을 제공합니다 .
- **단점(Cons)**: 로컬 머신이나 CI/CD 러너에 반드시 Docker가 설치·실행 중이어야 하며, 인메모리보다 실행 속도가 느리고 리소스를 더 많이 소모합니다 .

`OrderHub`에서 `BaseIntegrationTest` 패턴과 `Testcontainers`(PostgreSQL 15), 그리고 컨테이너가 동적으로 할당받은 JDBC URL을 Spring 설정에 주입하는 **`@DynamicPropertySource`**를 결합한 최적 구현 코드는 다음과 같습니다 .

```java
// [OrderHub 실전 구현] BaseIntegrationTest (컨텍스트 캐싱 + Testcontainers PostgreSQL 공유)
package com.orderhub.support;

import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@ActiveProfiles("integration-test")
@Testcontainers
public abstract class BaseIntegrationTest {

    @Container
    protected static final PostgreSQLContainer<?> postgres =
        new PostgreSQLContainer<>("postgres:15")
            .withDatabaseName("testdb")
            .withUsername("test")
            .withPassword("test");

    @DynamicPropertySource
    static void configureProperties(DynamicPropertyRegistry registry) {
        // Docker 컨테이너가 동적으로 띄운 포트와 접속 정보를 Spring DataSource에 바인딩
        registry.add("spring.datasource.url", postgres::getJdbcUrl);
        registry.add("spring.datasource.username", postgres::getUsername);
        registry.add("spring.datasource.password", postgres::getPassword);
    }
}
```

```java
// [OrderHub 실전 구현] BaseIntegrationTest를 상속받아 컨텍스트를 재사용하는 UserService 통합 테스트
package com.orderhub.user;

import com.orderhub.support.BaseIntegrationTest;
import com.orderhub.user.domain.User;
import com.orderhub.user.dto.CreateUserRequest;
import com.orderhub.user.dto.UserResponse;
import com.orderhub.user.repository.UserRepository;
import com.orderhub.user.service.UserService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;

class UserServicePostgresIntegrationTest extends BaseIntegrationTest {

    @Autowired
    private UserService userService;

    @Autowired
    private UserRepository userRepository;

    @Test
    void shouldPersistUserToRealPostgresDatabase() {
        // Arrange
        CreateUserRequest request = new CreateUserRequest("integration@example.com", "Integration Test");

        // Act: Service -> Repository -> 실제 PostgreSQL 15 컨테이너에 영속화
        UserResponse result = userService.createUser(request);

        // Assert
        assertThat(result.getId()).isNotNull();
        Optional<User> savedUser = userRepository.findById(result.getId());
        assertThat(savedUser).isPresent();
        assertThat(savedUser.get().getEmail()).isEqualTo("integration@example.com");
    }
}
```

### 단원 3 이해도 점검 퀴즈

Spring Boot 통합 테스트(@SpringBootTest)의 실행 속도를 최적화하기 위한 컨텍스트 캐싱(Context Caching) 전략으로 가장 올바른 것은 무엇입니까?

1. 모든 테스트 클래스마다 서로 다른 @ActiveProfiles를 지정하여 컨텍스트를 독립적으로 재시작시킨다.
2. 각 테스트 메서드가 끝날 때마다 @DirtiesContext를 선언하여 캐시 메모리를 비워준다.
3. 컨텍스트 재사용을 위해 모든 컨트롤러와 리포지토리 슬라이스 테스트를 @SpringBootTest로 통일한다.
4. 공통 설정(@SpringBootTest, @Testcontainers, 프로필)을 담은 추상 BaseIntegrationTest 클래스를 상속받게 하여 컨텍스트를 재사용한다.

**A.** 4

통합 테스트에서 가장 느린 부분은 컨텍스트 시작이므로, 동일한 프로필과 설정을 가진 BaseIntegrationTest를 상속받게 하여 Spring TestContext가 캐싱된 컨텍스트를 재사용하도록 하고 @DirtiesContext는 꼭 필요할 때만 써야 합니다.

OrderHub의 PaymentService가 외부 결제 게이트웨이 API를 호출(Outbound HTTP)할 때, 타임아웃 같은 장애 주입(Fault Injection)이나 첫 호출은 pending, 두 번째 호출은 success를 반환하는 상태 기반 시나리오(Scenarios)를 시뮬레이션하려면 어떤 도구가 가장 적합합니까?

1. MockMvc
2. WireMock
3. TestRestTemplate
4. @DataJpaTest

**A.** 2

아웃바운드 HTTP 호출에서 단순 정적 응답은 MockWebServer로 충분하지만, 정교한 요청 매칭, 장애 주입(타임아웃, 연결 리셋), 상태 기반 시나리오(Scenarios)를 시뮬레이션할 때는 WireMock을 사용해야 합니다.

Testcontainers는 Docker 컨테이너를 사용해 실제 PostgreSQL 등의 임시 인스턴스를 띄워주며, @DynamicPropertySource를 통해 동적으로 할당된 컨테이너의 JDBC URL을 Spring의 spring.datasource.url에 주입할 수 있다.

**A.** O

Testcontainers는 Docker로 실제 DB 컨테이너를 실행하며, @DynamicPropertySource와 DynamicPropertyRegistry.add()를 사용해 실행 시점의 JDBC URL, 사용자명, 비밀번호를 Spring 컨텍스트에 연결합니다.

---

## 단원 4: 엔드투엔드(E2E) 테스트와 마이크로서비스 계약 테스트(Contract Testing)

### 4.1 핵심 사용자 여정을 검증하는 End-to-End (E2E) 아키텍처

통합 테스트가 *"내 컴포넌트들이 서로 잘 맞물려 작동하는가?"*를 묻는다면, **엔드투엔드(E2E) 테스트**는 *"시스템 전체가 외부 사용자의 관점에서 올바르게 동작하는가?"*를 묻습니다 .

E2E 테스트는 느리고 깨지기 쉬우며 비용이 많이 들기 때문에 **절대 100% 커버리지를 목표로 해서는 안 됩니다** . 대신 예외적인 엣지 케이스는 단위·통합 테스트에 맡기고, E2E 테스트는 **"회원 가입 요청 → 실제 DB 저장 → 외부 환영 이메일 발송 → 201 응답 반환"**처럼 비즈니스 가치에 직결되는 **핵심 사용자 여정(Critical User Journeys)과 해피 패스(Happy Paths)**에만 집중해야 합니다 .

E2E 테스트를 안정적으로 구축하기 위한 4대 기술 원칙은 다음과 같습니다 :

1. **랜덤 포트 실행 (`webEnvironment = RANDOM_PORT`)**: CI/CD 파이프라인에서 병렬로 실행될 때 포트 충돌이 나지 않도록 랜덤 포트로 전체 앱을 띄웁니다 .
2. **실제 HTTP 클라이언트 사용**: `TestRestTemplate`뿐만 아니라, Spring WebFlux용으로 탄생했지만 Spring MVC 서블릿 앱에서도 유창한(fluent) 체이닝 API로 쓸 수 있는 **`WebTestClient`**, 또는 BDD 문법(Given/When/Then)이 풍부한 서드파티 라이브러리 **`RestAssured`**로 엔드포인트를 호출합니다 .
3. **실제 인프라 연동 (`Testcontainers`)**: H2 대신 PostgreSQL 컨테이너 등 실제 DB를 사용합니다 .
4. **외부 서드파티 API 스텁 (`WireMock`)**: 실제 외부 이메일 서버에 메일을 발송하지 않고 `@AutoConfigureWireMock(port = 0)`(랜덤 포트)으로 외부 API만 격리해 시뮬레이션합니다 .

```java
// [OrderHub 실전 구현] 회원 가입 전체 플로우 E2E 테스트 (RANDOM_PORT + Testcontainers + WireMock)
package com.orderhub.e2e;

import com.orderhub.user.dto.UserRequest;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.cloud.contract.wiremock.AutoConfigureWireMock;
import org.springframework.cloud.contract.wiremock.WireMockServerRunner;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

import static com.github.tomakehurst.wiremock.client.WireMock.*;
import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@AutoConfigureWireMock(port = 0) // WireMock 역시 포트 충돌 방지를 위해 랜덤 포트로 기동
@Testcontainers
class UserRegistrationE2ETest {

    @Autowired
    private TestRestTemplate restTemplate;

    @Container
    static PostgreSQLContainer<?> postgres =
        new PostgreSQLContainer<>("postgres:15")
            .withDatabaseName("testdb")
            .withUsername("test")
            .withPassword("test");

    @DynamicPropertySource
    static void configureProperties(DynamicPropertyRegistry registry) {
        registry.add("spring.datasource.url", postgres::getJdbcUrl);
        registry.add("spring.datasource.username", postgres::getUsername);
        registry.add("spring.datasource.password", postgres::getPassword);
        // 앱의 외부 이메일 서버 URL을 WireMock의 동적 포트로 라우팅
        registry.add("email.api.url", () -> "http://localhost:" + WireMockServerRunner.port());
    }

    @Test
    void shouldRegisterUserAndSendWelcomeEmail() {
        // 1. 외부 이메일 API(/send-email)를 WireMock으로 스텁
        stubFor(post("/send-email")
                .willReturn(aResponse()
                    .withStatus(200)
                    .withBody("{"status":"sent"}")));

        // 2. 실제 HTTP 계층을 통해 POST /api/register 호출
        UserRequest newUser = new UserRequest("alice", "password123", "alice@example.com");
        ResponseEntity<String> response = restTemplate
                .postForEntity("/api/register", newUser, String.class);

        // 3. HTTP 201 Created 응답 검증 (Controller -> Service -> Repo -> Postgres 통과)
        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.CREATED);

        // 4. 외부 이메일 API가 정확한 JSON 페이로드($.to == alice@example.com)로 호출되었는지 검증
        verify(postRequestedFor(urlEqualTo("/send-email"))
                .withRequestBody(matchingJsonPath("$.to", equalTo("alice@example.com"))));
    }
}
```

이 테스트 하나로 실제 HTTP 호출(`TestRestTemplate`), 실제 DB 저장(PostgreSQL 컨테이너), 외부 의존성 격리(`WireMock`), 그리고 `Controller → Service → Repo → DB → 외부 호출 → 응답`으로 이어지는 전체 풀스택 흐름이 완벽히 검증됩니다 .

### 4.2 소비자 주도 계약 테스트 (Contract Testing with Pact)

마이크로서비스(MSA) 환경에서 서비스 개수가 늘어나면 여러 서비스를 동시에 띄우는 E2E 테스트는 극도로 느리고 깨지기 쉬워집니다 . 예를 들어 `User Service`(Provider, 제공자) 개발팀이 응답 JSON의 필드명을 `name`에서 `fullName`으로 살짝 바꿨는데, 이를 호출하는 `Order Service`(Consumer, 소비자)가 장애를 일으킨다면 어떻게 해야 할까요 ?

이 문제를 해결하는 것이 **계약 테스트(Contract Testing)**, 특히 **소비자 주도 계약(CDC, Consumer-Driven Contracts)**입니다 . 마치 **콘센트 제조사(Provider)와 가전제품 제조사(Consumer)가 실제 냉장고와 발전소를 한자리에 모아 연결해 보는 대신, '220V 2구 규격 도면(Contract)' 하나를 공유하고 양쪽 공장에서 각자 그 도면에 맞는지 검사하는 것**과 같습니다 . 이렇게 하면 각 팀이 서로를 기다리지 않고 **독립적인 배포(Independent deployments)**를 할 수 있고, 스테이징이나 운영에 나가기 전 CI/CD 단계에서 호환성 파괴를 조기에 잡아내는 **Shift-Left 테스팅**이 가능해집니다 .

Spring 생태계에서는 **Spring Cloud Contract**나 언어 중립적인 표준인 **Pact**를 주로 사용하며, 계약 파일은 버전 관리 시스템이나 중앙 허브인 **Pact Broker**를 통해 공유하고 시맨틱 버저닝(Semantic Versioning)으로 관리합니다 .

```mermaid
sequenceDiagram
    participant C as Order Service (Consumer CI)
    participant B as Pact Broker (중앙 계약 허브)
    participant P as User Service (Provider CI)

    Note over C,B: 1. Consumer 파이프라인
    C->>C: OrderServicePactTest 실행 (MockServer 검증)
    C->>B: 계약 파일(order-service-user-service.json) 생성 및 업로드 (브랜치/환경 태그)
    Note over B,P: 2. Provider 파이프라인
    P->>B: 최신 Pact 계약 파일 다운로드
    P->>P: 실제 Spring Boot 앱(RANDOM_PORT) 대상으로 UserServiceContractTest 실행
    alt 계약 일치 (id, name 필드 및 200 OK 정상)
        P-->>P: 검증 통과 (Provider 안전하게 배포 가능)
    else 계약 위반 (예: name -> fullName 변경)
        P-->>P: 빌드 실패 (Consumer 장애 사전 차단!)
    end
```

`OrderHub` 플랫폼에서 주문을 생성할 때 사용자 정보를 조회하는 **`order-service`(Consumer)**와 `/api/users/{id}`를 제공하는 **`user-service`(Provider)** 양측의 Pact 계약 테스트 구현 코드는 다음과 같습니다 .

```java
// [OrderHub 실전 구현 1] Consumer 측 (order-service): 기대하는 요청/응답 계약 정의 및 계약 파일 생성
package com.orderhub.order.contract;

import au.com.dius.pact.consumer.MockServer;
import au.com.dius.pact.consumer.dsl.PactDslWithProvider;
import au.com.dius.pact.consumer.junit5.PactConsumerTestExt;
import au.com.dius.pact.consumer.junit5.PactTestFor;
import au.com.dius.pact.core.model.RequestResponsePact;
import au.com.dius.pact.core.model.annotations.Pact;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.Map;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertTrue;

@ExtendWith(PactConsumerTestExt.class)
public class OrderServicePactConsumerTest {

    // 1. Consumer가 기대하는 Provider(user-service)의 API 계약을 정의
    @Pact(consumer = "order-service", provider = "user-service")
    public RequestResponsePact createPact(PactDslWithProvider builder) {
        return builder
            .given("User with ID 100 exists")
            .uponReceiving("Request to fetch user 100")
                .path("/api/users/100")
                .method("GET")
            .willRespondWith()
                .status(200)
                .headers(Map.of("Content-Type", "application/json"))
                .body("{"id":100,"name":"Alice"}")
            .toPact();
    }

    // 2. Pact 내장 MockServer를 상대로 Consumer 클라이언트가 응답을 정상 파싱하는지 검증
    // 테스트 통과 시 order-service-user-service.json 계약 파일이 생성되어 Pact Broker로 업로드됨
    @Test
    @PactTestFor(pactMethod = "createPact")
    void verifyUserApi(MockServer mockServer) throws IOException {
        URL url = new URL(mockServer.getUrl() + "/api/users/100");
        HttpURLConnection conn = (HttpURLConnection) url.openConnection();
        conn.setRequestMethod("GET");

        String response = new BufferedReader(new InputStreamReader(conn.getInputStream()))
                .lines().collect(Collectors.joining("
"));

        assertTrue(response.contains("Alice"));
    }
}
```

```java
// [OrderHub 실전 구현 2] Provider 측 (user-service): Pact Broker에서 계약을 가져와 실제 Spring Boot 앱 검증
package com.orderhub.user.contract;

import au.com.dius.pact.provider.junit5.HttpTestTarget;
import au.com.dius.pact.provider.junit5.PactVerificationContext;
import au.com.dius.pact.provider.junit5.PactVerificationInvocationContextProvider;
import au.com.dius.pact.provider.junitsupport.Provider;
import au.com.dius.pact.provider.junitsupport.loader.PactBroker;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.TestTemplate;
import org.junit.jupiter.api.extension.ExtendWith;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT) // Mock 서버가 아닌 실제 앱 구동
@Provider("user-service")
@PactBroker(host = "pact-broker.mycompany.com", port = "80")
public class UserServiceContractProviderTest {

    @LocalServerPort
    private int port;

    @BeforeEach
    void setup(PactVerificationContext context) {
        // 실제 기동된 Spring Boot 앱의 로컬 포트를 검증 타겟으로 설정
        context.setTarget(new HttpTestTarget("localhost", port));
    }

    @TestTemplate
    @ExtendWith(PactVerificationInvocationContextProvider.class)
    void verifyPacts(PactVerificationContext context) {
        // API 경로, 요청/응답 스키마, 상태 코드를 계약과 대조 (예: name -> fullName 변경 시 즉시 실패!)
        context.verifyInteraction();
    }
}
```

### 4.3 `OrderHub` 프로젝트 종합 테스트 아키텍처 요약표

마지막으로 우리가 설계한 `OrderHub` (Spring Boot 4.1.2 MVC) 프로젝트의 전체 테스트 전략과 도구 선택 기준을 한눈에 볼 수 있도록 정리했습니다 .

<!--prettier-ignore-->
| 검증 계층 및 방향                            | 테스트 분류               | 핵심 어노테이션 및 도구                                                                                                                  | 외부 의존성 처리 방식                                                                 | CI/CD 파이프라인 실행 전략                                                    |
| :------------------------------------------- | :------------------------ | :--------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------ | :---------------------------------------------------------------------------- |
| **Service 비즈니스 로직**                    | 단위 테스트 (Unit)        | `@ExtendWith(MockitoExtension.class)`, `@Mock`, `@InjectMocks`, `ArgumentCaptor`, `BDDMockito`                                           | `UserRepository`, `EmailService` 등 모든 외부 의존성을 100% Mock 격리                 | 모든 커밋/빌드마다 병렬 실행 (가장 빠름, 70~80% 비중)                         |
| **Controller (Inbound HTTP)**                | 웹 슬라이스 (Component)   | `@WebMvcTest`, `MockMvc`, `ObjectMapper`, `@MockBean`                                                                                    | 서블릿 컨테이너 없이 MVC만 로드, 하위 `Service`는 MockBean 격리                       | 모든 PR마다 실행 (라우팅, JSON 직렬화, 에러 응답 검증)                        |
| **Repository (Persistence)**                 | DB 슬라이스 (Component)   | `@DataJpaTest`, H2 In-Memory DB                                                                                                          | 웹/서비스 빈 제외, JPA 매핑만 빠르게 확인                                             | 모든 PR마다 실행 (빠른 엔티티·쿼리 스모크 체크)                               |
| **Controller ↔ Service ↔ DB / Outbound API** | 통합 테스트 (Integration) | `BaseIntegrationTest` (`@SpringBootTest`, `@Testcontainers` Postgres, `WireMock`/`MockWebServer`)                                        | 내부 컴포넌트와 DB는 **실제(Testcontainers)** 사용, 외부 서드파티만 **WireMock** 격리 | 모든 PR 게이트키퍼로 실행 (컨텍스트 캐싱으로 속도 최적화, 15~20% 비중)        |
| **MSA 서비스 간 API 호환성**                 | 계약 테스트 (Contract)    | Pact (`@Pact`, `PactConsumerTestExt`, `@Provider`, `@PactBroker`) 또는 Spring Cloud Contract                                             | Consumer는 Pact MockServer, Provider는 실제 Spring Boot 앱(`RANDOM_PORT`) 구동        | Consumer/Provider 각 배포 파이프라인에서 독립 실행 (호환성 파괴 시 배포 차단) |
| **전체 시스템 핵심 워크플로우**              | 엔드투엔드 (E2E)          | `@SpringBootTest(RANDOM_PORT)`, `TestRestTemplate` / `WebTestClient` / `RestAssured`, `Testcontainers`, `@AutoConfigureWireMock(port=0)` | 실제 HTTP 포트 + 실제 Postgres 컨테이너 + 외부 이메일 API만 WireMock 스텁             | 핵심 해피 패스(5~10%)만 선별하여 배포 파이프라인에서 실행                     |

### 단원 4 이해도 점검 퀴즈

OrderHub의 회원 가입 E2E 테스트(UserRegistrationE2ETest)를 설계할 때 적용해야 하는 베스트 프랙티스로 가장 적절한 것은 무엇입니까?

1. 100% 코드 커버리지를 달성하기 위해 모든 null 입력과 경계값 예외 케이스를 E2E 테스트로 작성한다.
2. 실제 운영 환경과 동일해야 하므로 외부 서드파티 이메일 서버에도 실제 이메일을 발송하도록 설정한다.
3. CI/CD 병렬 실행 시 포트 충돌을 막기 위해 RANDOM_PORT를 사용하고, DB는 Testcontainers를, 외부 이메일 API는 WireMock으로 스텁한다.
4. E2E 테스트에서는 실제 HTTP 호출 대신 항상 @WebMvcTest와 H2 인메모리 DB만 사용해야 한다.

**A.** 3

E2E 테스트는 느리고 비용이 크므로 핵심 사용자 여정(해피 패스)에만 집중하고, RANDOM_PORT로 포트 충돌을 방지하며, DB는 Testcontainers로 실제와 같게 하되 외부 서드파티 API는 WireMock 등으로 스텁하여 격리해야 합니다.

Pact를 활용한 소비자 주도 계약 테스트(Consumer-Driven Contract Testing)의 CI/CD 동작 방식으로 옳은 것은 무엇입니까?

1. Consumer(order-service)가 기대하는 계약을 정의해 Pact Broker에 발행하면, Provider(user-service)가 실제 Spring Boot 앱을 띄워 그 계약을 만족하는지 검증한다.
2. Provider가 먼저 계약을 작성해 Consumer에게 강제하며, Provider 측 검증은 실제 앱을 띄우지 않고 MockServer로만 수행한다.
3. 계약 테스트를 실행하려면 Consumer와 Provider 두 마이크로서비스를 반드시 동일한 Docker 컨테이너 안에 동시에 띄워야 한다.
4. Provider의 응답 JSON 필드명이 name에서 fullName으로 바뀌어도 HTTP 상태 코드가 200이면 Pact 계약 검증은 항상 통과한다.

**A.** 1

소비자 주도 계약(CDC)에서는 Consumer가 기대치를 정의해 Pact 파일(JSON)을 Pact Broker에 업로드하고, Provider는 실제 Spring Boot 앱(RANDOM_PORT)을 띄워 API 경로, 상태 코드, 요청/응답 스키마(예: name 필드)를 검증함으로써 호환성 파괴 시 배포를 차단합니다.
