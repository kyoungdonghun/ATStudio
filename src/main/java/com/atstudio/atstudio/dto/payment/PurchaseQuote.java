package com.atstudio.atstudio.dto.payment;

import com.atstudio.atstudio.entity.enums.UserType;
import java.math.BigDecimal;
import java.util.List;

public record PurchaseQuote(String quoteId, String termsVersion, String priceVersion, String rightsVersion,
                            String planName, UserType userType, int downloadPerDay,
                            int maxWhitelistChannels, int maxPlaylists,
                            BigDecimal monthlyListPrice, BigDecimal nextAmount, String rightsScope,
                            String cancellationMethod, List<String> confirmations, String renewalConsent) {}
