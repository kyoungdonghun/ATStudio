package com.atstudio.atstudio.security;

import com.atstudio.atstudio.entity.enums.UserRole;
import jakarta.servlet.FilterChain;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.springframework.security.core.userdetails.UsernameNotFoundException;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.security.authentication.TestingAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.web.context.RequestAttributeSecurityContextRepository;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class JwtAuthenticationFilterTest {

    @Mock
    private JwtTokenProvider jwtTokenProvider;

    @Mock
    private CustomUserDetailsService userDetailsService;

    @Mock
    private FilterChain filterChain;

    @InjectMocks
    private JwtAuthenticationFilter filter;

    @AfterEach
    void clearSecurityContext() {
        SecurityContextHolder.clearContext();
    }

    @Test
    void nonBearerAuthorizationIsIgnored() throws Exception {
        MockHttpServletRequest request = new MockHttpServletRequest();
        request.addHeader("Authorization", "Basic credentials");
        MockHttpServletResponse response = new MockHttpServletResponse();

        filter.doFilterInternal(request, response, filterChain);

        verify(filterChain).doFilter(request, response);
        verify(jwtTokenProvider, never()).validateAccessToken("Basic credentials");
        assertThat(SecurityContextHolder.getContext().getAuthentication()).isNull();
    }

    @Test
    void validBearerTokenAuthenticatesResolvedUser() throws Exception {
        MockHttpServletRequest request = bearerRequest("valid-token");
        MockHttpServletResponse response = new MockHttpServletResponse();
        CustomUserDetails userDetails = CustomUserDetails.builder()
                .id(7L)
                .email("user@example.com")
                .password("encoded-password")
                .role(UserRole.USER)
                .build();
        when(jwtTokenProvider.validateAccessToken("valid-token")).thenReturn(TokenValidationResult.VALID);
        when(jwtTokenProvider.getUserID("valid-token")).thenReturn(7L);
        when(userDetailsService.loadUserById(7L)).thenReturn(userDetails);

        filter.doFilterInternal(request, response, filterChain);

        assertThat(SecurityContextHolder.getContext().getAuthentication())
                .isNotNull()
                .extracting(authentication -> authentication.getPrincipal())
                .isSameAs(userDetails);
        verify(filterChain).doFilter(request, response);
    }

    @Test
    void removedAccountClearsStaleAuthenticationAndContinuesAsAnonymous() throws Exception {
        MockHttpServletRequest request = bearerRequest("stale-account-token");
        MockHttpServletResponse response = new MockHttpServletResponse();
        SecurityContextHolder.getContext().setAuthentication(new TestingAuthenticationToken("stale", null));
        when(jwtTokenProvider.validateAccessToken("stale-account-token")).thenReturn(TokenValidationResult.VALID);
        when(jwtTokenProvider.getUserID("stale-account-token")).thenReturn(7L);
        when(userDetailsService.loadUserById(7L))
                .thenThrow(new UsernameNotFoundException("deactivated"));

        filter.doFilterInternal(request, response, filterChain);

        assertThat(SecurityContextHolder.getContext().getAuthentication()).isNull();
        assertThat(response.getHeader("X-Token-Expired")).isNull();
        verify(filterChain).doFilter(request, response);
    }

    @ParameterizedTest
    @CsvSource({
            "GET, /api/questions/17/attachments/4, true",
            "GET, /api/company-certifications/7/documents/93, true",
            "POST, /api/questions/17/attachments/4, false",
            "GET, /api/questions/17, false",
            "GET, /api/tracks/1/download, false"
    })
    void streamingAuthenticationSurvivesOnlyTheSameRequest(String method, String path, boolean streaming)
            throws Exception {
        var repository = new RequestAttributeSecurityContextRepository();
        var request = bearerRequest("stream");
        request.setMethod(method);
        request.setContextPath("/test");
        request.setRequestURI("/test" + path);
        var user = CustomUserDetails.builder().id(7L).email("user@example.invalid")
                .password("encoded").role(UserRole.USER).build();
        when(jwtTokenProvider.validateAccessToken("stream")).thenReturn(TokenValidationResult.VALID);
        when(jwtTokenProvider.getUserID("stream")).thenReturn(7L);
        when(userDetailsService.loadUserById(7L)).thenReturn(user);

        filter.doFilter(request, new MockHttpServletResponse(), filterChain);
        SecurityContextHolder.clearContext();
        request.setDispatcherType(jakarta.servlet.DispatcherType.ASYNC);
        assertThat(repository.containsContext(request)).isEqualTo(streaming);
        if (streaming) {
            var restored = repository.loadDeferredContext(request).get().getAuthentication();
            assertThat(restored.getPrincipal()).isSameAs(user);
            assertThat(restored.getAuthorities()).isEqualTo(user.getAuthorities());
        }
        assertThat(request.getSession(false)).isNull();
        assertThat(repository.containsContext(new MockHttpServletRequest(method, path))).isFalse();
    }

    @Test
    void expiredStreamingRequestHasNoDispatchIdentity() throws Exception {
        var request = bearerRequest("expired");
        request.setMethod("GET");
        request.setRequestURI("/api/questions/17/attachments/4");
        when(jwtTokenProvider.validateAccessToken("expired")).thenReturn(TokenValidationResult.EXPIRED);
        filter.doFilter(request, new MockHttpServletResponse(), filterChain);
        assertThat(new RequestAttributeSecurityContextRepository().containsContext(request)).isFalse();
    }

    @Test
    void expiredBearerTokenClearsAuthenticationAndSignalsExpiry() throws Exception {
        MockHttpServletRequest request = bearerRequest("expired-token");
        MockHttpServletResponse response = new MockHttpServletResponse();
        SecurityContextHolder.getContext().setAuthentication(new TestingAuthenticationToken("stale", null));
        when(jwtTokenProvider.validateAccessToken("expired-token")).thenReturn(TokenValidationResult.EXPIRED);

        filter.doFilterInternal(request, response, filterChain);

        assertThat(SecurityContextHolder.getContext().getAuthentication()).isNull();
        assertThat(response.getHeader("X-Token-Expired")).isEqualTo("true");
        verify(filterChain).doFilter(request, response);
    }

    @Test
    void invalidBearerTokenClearsAuthenticationWithoutExpirySignal() throws Exception {
        MockHttpServletRequest request = bearerRequest("invalid-token");
        MockHttpServletResponse response = new MockHttpServletResponse();
        SecurityContextHolder.getContext().setAuthentication(new TestingAuthenticationToken("stale", null));
        when(jwtTokenProvider.validateAccessToken("invalid-token")).thenReturn(TokenValidationResult.INVALID);

        filter.doFilterInternal(request, response, filterChain);

        assertThat(SecurityContextHolder.getContext().getAuthentication()).isNull();
        assertThat(response.getHeader("X-Token-Expired")).isNull();
        verify(filterChain).doFilter(request, response);
    }

    private MockHttpServletRequest bearerRequest(String token) {
        MockHttpServletRequest request = new MockHttpServletRequest();
        request.addHeader("Authorization", "Bearer " + token);
        return request;
    }
}
