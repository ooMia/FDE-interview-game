plugins {
    java
    id("org.springframework.boot") version "4.1.2"
    id("io.spring.dependency-management") version "1.1.7"
    id("com.palantir.git-version") version "5.2.0"
    id("com.diffplug.spotless") version "8.11.0"
    id("com.autonomousapps.dependency-analysis") version "3.20.4"
    id("io.freefair.lombok") version "9.8.3"
} 

group = "com.fde"

// https://github.com/palantir/gradle-git-version
// ./gradlew printVersion
val gitVersion: groovy.lang.Closure<String> by extra
val versionDetails: groovy.lang.Closure<com.palantir.gradle.gitversion.VersionDetails> by extra

val rawGitVersion = gitVersion()
val isDirty = rawGitVersion.endsWith(".dirty")
val dirtySuffix = if (isDirty) ".dirty" else ""
val details = versionDetails()

version = when {
    details.isCleanTag && !isDirty -> details.lastTag
    !details.lastTag.isNullOrEmpty() -> "${details.lastTag}-${details.commitDistance}-${details.gitHash}$dirtySuffix-SNAPSHOT"
    !details.gitHash.isNullOrEmpty() -> "${details.gitHash}$dirtySuffix-SNAPSHOT"
    else -> "unspecified"
}

java {
    toolchain {
        languageVersion = JavaLanguageVersion.of(25)
    }
}

repositories {
    mavenCentral()
}

dependencies {
    implementation("org.springframework.boot:spring-boot-starter-webmvc")
    testImplementation("org.springframework.boot:spring-boot-starter-webmvc-test")
    testImplementation("org.springframework.boot:spring-boot-starter-test")

    implementation("org.springframework.boot:spring-boot-starter-data-jpa")
    testImplementation("org.springframework.boot:spring-boot-starter-data-jpa-test")

    // H2 for embedded database in tests
    testRuntimeOnly("com.h2database:h2")

    implementation("org.springframework.boot:spring-boot-starter-validation")
    implementation("org.springframework.boot:spring-boot-starter-actuator")

    // OpenAPI/Swagger
    implementation("org.springdoc:springdoc-openapi-starter-webmvc-ui:3.2.0")

    // Lombok-MapStruct binding for proper annotation processor ordering
    implementation("org.mapstruct:mapstruct:1.6.3")
    annotationProcessor("org.mapstruct:mapstruct-processor:1.6.3")
    annotationProcessor("org.projectlombok:lombok-mapstruct-binding:0.2.0")

    // Database: 런타임용 PostgreSQL 드라이버
    runtimeOnly("org.postgresql:postgresql")
    // Test dependencies
    testImplementation("org.testcontainers:testcontainers-postgresql")
    testImplementation("org.springframework.boot:spring-boot-testcontainers")
    testImplementation("org.testcontainers:testcontainers-junit-jupiter")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")
}

tasks.withType<Test>().configureEach {
    useJUnitPlatform()
}

tasks.withType<JavaCompile>().configureEach {
    options.compilerArgs.addAll(listOf("-Xlint:unchecked", "-Xlint:deprecation", "-parameters"))
}
