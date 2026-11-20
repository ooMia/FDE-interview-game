package com.fde.jerver;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.data.jpa.repository.config.EnableJpaAuditing;

@SpringBootApplication
@EnableJpaAuditing
public class JerverApplication {

    public static void main(String[] args) {
        SpringApplication.run(JerverApplication.class, args);
    }
}