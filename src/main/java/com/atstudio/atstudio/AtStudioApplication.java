package com.atstudio.atstudio;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class AtStudioApplication {

    public static void main(String[] args) {
        if (AtStudioApplication.class.getClassLoader().getResource("atstudio-sales-release") != null) {
            throw new IllegalStateException("Use the sales release entry point");
        }
        SpringApplication.run(AtStudioApplication.class, args);
    }

}
