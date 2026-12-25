package com.atstudio.atstudio.security;

import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.service.B2TrialService;
import com.atstudio.atstudio.service.B2TrialWorkGate;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import lombok.RequiredArgsConstructor;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.security.core.userdetails.UsernameNotFoundException;
import org.springframework.security.web.authentication.WebAuthenticationDetailsSource;
import org.springframework.security.web.context.RequestAttributeSecurityContextRepository;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.regex.Pattern;

@Component
@RequiredArgsConstructor
public class JwtAuthenticationFilter extends OncePerRequestFilter {

    private static final Pattern PRIVATE_STREAM = Pattern.compile(
            "/api/(?:questions/[0-9]+/attachments|company-certifications/[0-9]+/documents)/[0-9]+");
    private static final RequestAttributeSecurityContextRepository REQUEST_CONTEXT =
            new RequestAttributeSecurityContextRepository();

    private final JwtTokenProvider jwtTokenProvider;
    private final CustomUserDetailsService userDetailsService;

    @org.springframework.beans.factory.annotation.Autowired(required = false)
    private B2TrialService trial;
    @org.springframework.beans.factory.annotation.Autowired(required = false)
    private B2TrialWorkGate trialGate;

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response,
                                    FilterChain filterChain) throws ServletException, IOException {
        if (B2TestRelease.packaged()) {
            String path = request.getRequestURI().substring(request.getContextPath().length());
            String action = request.getMethod() + " " + path;
            // Withdrawal takes the exclusive gate itself. Public playback never waits on trial state.
            if (!"DELETE /api/users/me".equals(action) && !"POST /api/auth/logout".equals(action)
                    && (request.getHeader("Authorization") != null || action.startsWith("POST /api/auth/")
                    || action.equals("POST /api/users") || action.equals("GET /api/auth/verify-email"))) {
                try {
                    boolean admitted = trialGate.runIfOpen(() -> {
                        try {
                            authenticate(request, response, filterChain);
                            return true;
                        } catch (IOException | ServletException ex) {
                            throw new DispatchFailure(ex);
                        }
                    }, false);
                    if (!admitted) {
                        if (publicRead(request.getMethod(), path)) anonymous(request, response, filterChain);
                        else deny(response, "TRIAL_CLOSED");
                    }
                    return;
                } catch (DispatchFailure ex) {
                    if (ex.getCause() instanceof IOException io) throw io;
                    throw (ServletException) ex.getCause();
                }
            }
        }
        authenticate(request, response, filterChain);
    }

    private void authenticate(HttpServletRequest request, HttpServletResponse response,
                              FilterChain filterChain) throws ServletException, IOException {
        String token = resolveToken(request);

        if (token == null) {
            filterChain.doFilter(request, response);
            return;
        }

        TokenValidationResult result = jwtTokenProvider.validateAccessToken(token);

        if (result == TokenValidationResult.VALID) {
            Long userID = jwtTokenProvider.getUserID(token);
            try {
                UserDetails userDetails = userDetailsService.loadUserById(userID);
                if (B2TestRelease.packaged()) {
                    var details = (CustomUserDetails) userDetails;
                    var identity = trial.identity(userID, details.getRole());
                    var state = identity.access();
                    if (!details.getRole().name().equals(jwtTokenProvider.getRole(token))
                            || !identity.matches(jwtTokenProvider.trialBinding(token))) {
                        if (state == B2TrialService.Access.CLOSED && !publicRead(request.getMethod(),
                                request.getRequestURI().substring(request.getContextPath().length())))
                            deny(response, "TRIAL_CLOSED");
                        else anonymous(request, response, filterChain);
                        return;
                    }
                    String path = request.getRequestURI().substring(request.getContextPath().length());
                    String action = request.getMethod() + " " + path;
                    if (state != B2TrialService.Access.CURRENT && !"POST /api/auth/logout".equals(action)) {
                        if (publicRead(request.getMethod(), path) || "POST /api/auth/refresh".equals(action)
                                || "POST /api/auth/login".equals(action)) {
                            anonymous(request, response, filterChain);
                            return;
                        }
                        if (state != B2TrialService.Access.PENDING) {
                            deny(response, state == B2TrialService.Access.CLOSED ? "TRIAL_CLOSED" : "RESOURCE_NOT_ACCESS");
                            return;
                        }
                        if (!("GET /api/users/me".equals(action) || "DELETE /api/users/me".equals(action)
                                || "POST /api/users/me/trial-consent".equals(action))) {
                            deny(response, "TRIAL_CONSENT_REQUIRED");
                            return;
                        }
                    }
                }
                UsernamePasswordAuthenticationToken authentication =
                        new UsernamePasswordAuthenticationToken(userDetails, null, userDetails.getAuthorities());
                authentication.setDetails(new WebAuthenticationDetailsSource().buildDetails(request));
                SecurityContextHolder.getContext().setAuthentication(authentication);
                // StreamingResponseBody finishes on a second dispatch of this request.
                // Keep its verified identity request-local so authorization runs again without a session.
                if (!B2TestRelease.packaged() && "GET".equals(request.getMethod())
                        && PRIVATE_STREAM.matcher(request.getRequestURI()
                                .substring(request.getContextPath().length())).matches()) {
                    REQUEST_CONTEXT.saveContext(SecurityContextHolder.getContext(), request, response);
                }
            } catch (UsernameNotFoundException deactivatedOrRemoved) {
                SecurityContextHolder.clearContext();
            }

        } else if (result == TokenValidationResult.EXPIRED) {
            SecurityContextHolder.clearContext();
            response.addHeader("X-Token-Expired", "true");

        } else {
            SecurityContextHolder.clearContext();
        }

        filterChain.doFilter(request, response);
    }

    private static boolean publicRead(String method, String path) {
        return ("GET".equals(method) || "HEAD".equals(method))
                && path.matches("/api/(tracks(/[0-9]+(/stream)?)?|albums(/[0-9]+)?|tags(/available)?"
                + "|notices(/[0-9]+(/attachments/[0-9]+)?)?|subscriptions(/[0-9]+)?|utils/public-capabilities)")
                || "POST".equals(method) && (path.equals("/api/tracks/batch")
                || path.equals("/api/marketing/unsubscribe"));
    }

    private static void anonymous(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        SecurityContextHolder.clearContext();
        chain.doFilter(request, response);
    }

    private static void deny(HttpServletResponse response, String code) throws IOException {
        SecurityContextHolder.clearContext();
        response.setStatus(HttpServletResponse.SC_FORBIDDEN);
        response.setContentType("application/json;charset=UTF-8");
        response.getWriter().write("{\"status\":403,\"errorCode\":\"" + code + "\",\"message\":\"" + code + "\"}");
    }

    private static final class DispatchFailure extends RuntimeException {
        private DispatchFailure(Exception ex) { super(ex); }
    }

    private String resolveToken(HttpServletRequest request) {
        String bearer = request.getHeader("Authorization");
        if (bearer != null && bearer.startsWith("Bearer ")) {
            return bearer.substring(7);
        }
        return null;
    }
}
