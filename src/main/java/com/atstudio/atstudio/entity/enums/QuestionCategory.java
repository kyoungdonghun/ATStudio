package com.atstudio.atstudio.entity.enums;

public enum QuestionCategory {
    DOWNLOAD, PAYMENT, COPYRIGHT, PRODUCTION, OTHER,
    PRIVACY_ACCESS, PRIVACY_CORRECTION, PRIVACY_DELETION, PRIVACY_RESTRICTION, PRIVACY_WITHDRAWAL;

    public boolean isRightsRequest() {
        return name().startsWith("PRIVACY_");
    }
}
