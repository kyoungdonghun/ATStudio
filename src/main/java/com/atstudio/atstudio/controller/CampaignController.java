package com.atstudio.atstudio.controller;

import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.campaign.CampaignService;
import com.atstudio.atstudio.service.campaign.CampaignRecipient;
import com.atstudio.atstudio.service.campaign.MarketingPreferenceService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController @RequiredArgsConstructor
@org.springframework.boot.autoconfigure.condition.ConditionalOnProperty(name="app.listening.enabled", havingValue="false", matchIfMissing=true)
@RequestMapping("/api")
public class CampaignController {
    private final CampaignService campaigns;
    private final MarketingPreferenceService preferences;

    @PostMapping("/admin/mail-campaigns") @PreAuthorize("hasRole('ADMIN')") @ResponseStatus(HttpStatus.CREATED)
    public CampaignService.View create(@Valid @RequestBody CampaignService.Draft request,
                                       @AuthenticationPrincipal CustomUserDetails admin) {
        return campaigns.create(request, admin.getId());
    }
    @GetMapping("/admin/mail-campaigns") @PreAuthorize("hasRole('ADMIN')")
    public List<CampaignService.View> list(@RequestParam(defaultValue = "0") int page) {
        return campaigns.list(page);
    }
    @GetMapping("/admin/mail-campaigns/{id}") @PreAuthorize("hasRole('ADMIN')")
    public CampaignService.View get(@PathVariable long id) { return campaigns.get(id); }
    @GetMapping("/admin/mail-campaigns/{id}/recipients") @PreAuthorize("hasRole('ADMIN')")
    public List<CampaignService.RecipientAudit> audit(@PathVariable long id, @RequestParam CampaignRecipient.Status status,
                                                      @RequestParam(defaultValue = "0") int page) {
        return campaigns.audit(id,status,page);
    }
    @PostMapping("/admin/mail-campaigns/{id}/publish") @PreAuthorize("hasRole('ADMIN')")
    public CampaignService.View publish(@PathVariable long id, @AuthenticationPrincipal CustomUserDetails admin) {
        return campaigns.publish(id, admin.getId());
    }

    @GetMapping("/users/me/marketing") @PreAuthorize("hasRole('USER')")
    public MarketingPreferenceService.Preference preference(@AuthenticationPrincipal CustomUserDetails member) {
        return preferences.get(member.getId());
    }
    public record Choice(@NotNull Boolean allowed, String version) {}
    @PutMapping("/users/me/marketing") @PreAuthorize("hasRole('USER')")
    public MarketingPreferenceService.Preference change(@AuthenticationPrincipal CustomUserDetails member,
                                                        @Valid @RequestBody Choice request) {
        return preferences.change(member.getId(), request.allowed(), request.version());
    }
    public record Unsubscribe(String token) {
        @Override public String toString() { return "Marketing unsubscribe"; }
    }
    @PostMapping("/marketing/unsubscribe") @ResponseStatus(HttpStatus.NO_CONTENT)
    public void unsubscribe(@RequestBody Unsubscribe request) { preferences.unsubscribe(request.token()); }
}
