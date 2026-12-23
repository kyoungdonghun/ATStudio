package com.atstudio.atstudio.config;

import org.springframework.context.annotation.Condition;
import org.springframework.context.annotation.ConditionContext;
import org.springframework.core.type.AnnotatedTypeMetadata;

import java.io.IOException;
import java.util.Collections;

public final class SalesDomain implements Condition {
    @Override
    public boolean matches(ConditionContext context, AnnotatedTypeMetadata metadata) {
        return enabled(context.getClassLoader());
    }

    public static boolean enabled(ClassLoader loader) {
        try {
            int markers = Collections.list(loader.getResources("atstudio-sales-release")).size()
                    + Collections.list(loader.getResources("atstudio-sales-candidate")).size();
            if (markers > 1 || (markers == 1 && loader.getResource("atstudio-b2-test") != null)) {
                throw new IllegalStateException("Mixed sales archives");
            }
            return markers == 1;
        } catch (IOException failure) {
            throw new IllegalStateException("Cannot verify archive markers", failure);
        }
    }
}
