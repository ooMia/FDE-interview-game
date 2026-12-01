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
val gitVersion = extra["gitVersion"] as groovy.lang.Closure<String>
val versionDetails = extra["versionDetails"] as groovy.lang.Closure<com.palantir.gradle.gitversion.VersionDetails>

val rawGitVersion: String = gitVersion()
val isDirty: Boolean = rawGitVersion.endsWith(".dirty")
val dirtySuffix: String = if (isDirty) ".dirty" else ""
val details: com.palantir.gradle.gitversion.VersionDetails = versionDetails()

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
    implementation("org.springframework.boot:spring-boot-starter-webflux")
    implementation("org.springframework.boot:spring-boot-starter-data-jpa")

    implementation("org.springframework.boot:spring-boot-starter-validation")
    implementation("org.springframework.boot:spring-boot-starter-actuator")

    runtimeOnly("org.postgresql:postgresql")
    runtimeOnly("com.h2database:h2")

    // OpenAPI/Swagger
    implementation("org.springdoc:springdoc-openapi-starter-webmvc-ui:3.2.0")

    // Lombok-MapStruct binding for proper annotation processor ordering
    implementation("org.mapstruct:mapstruct:1.6.3")
    annotationProcessor("org.mapstruct:mapstruct-processor:1.6.3")
    annotationProcessor("org.projectlombok:lombok-mapstruct-binding:0.2.0")

    // ./gradlew dependencies --configuration testCompileClasspath
    testImplementation("org.springframework.boot:spring-boot-starter-test")
    testImplementation("org.springframework.boot:spring-boot-starter-webmvc-test")
    testImplementation("org.springframework.boot:spring-boot-starter-data-jpa-test")
    testImplementation("org.springframework.boot:spring-boot-starter-restclient-test")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")

    testImplementation("org.springframework.boot:spring-boot-testcontainers")
    testImplementation("org.testcontainers:testcontainers-junit-jupiter")
    testImplementation("org.testcontainers:testcontainers-postgresql")
    testRuntimeOnly("com.h2database:h2")
}

tasks.withType<Test>().configureEach {
    useJUnitPlatform()
}

tasks.named<Test>("test") {
    exclude("**/*IntegrationTest.class")
}

tasks.register<Test>("integrationTest") {
    description = "Runs integration tests against the configured integration database."
    group = "verification"
    dependsOn(tasks.testClasses)
    testClassesDirs = sourceSets["test"].output.classesDirs
    classpath = sourceSets["test"].runtimeClasspath
    include("**/*IntegrationTest.class")
    shouldRunAfter(tasks.test)
}

tasks.named("check") {
    dependsOn("integrationTest")
}

tasks.withType<JavaCompile>().configureEach {
    options.compilerArgs.addAll(listOf("-Xlint:unchecked", "-Xlint:deprecation", "-parameters"))
}

spotless {
    java {
        target("src/**/*.java")
        palantirJavaFormat()
    }
}