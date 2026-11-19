plugins {
	java
	id("org.springframework.boot") version "4.1.2"
	id("io.spring.dependency-management") version "1.1.7"
    id("com.palantir.git-version") version "5.2.0"
}

group = "com.fde"

// https://github.com/palantir/gradle-git-version
// ./gradlew printVersion
val versionDetails: groovy.lang.Closure<com.palantir.gradle.gitversion.VersionDetails> by extra
val details = versionDetails()
version = when {
    details.isCleanTag -> details.lastTag
    details.lastTag.isNotEmpty() -> "${details.lastTag}-${details.commitDistance}-${details.gitHash}-SNAPSHOT"
    details.gitHash.isNotEmpty() -> "${details.gitHash}-SNAPSHOT"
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
	testRuntimeOnly("org.junit.platform:junit-platform-launcher")
}

tasks.withType<Test> {
	useJUnitPlatform()
}