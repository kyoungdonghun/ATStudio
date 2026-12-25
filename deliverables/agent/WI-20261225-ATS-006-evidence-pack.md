# Evidence Pack · WI-20261225-ATS-006

## Summary

2026-12-25 KST · cr · Independent Windows checks passed for the reviewed A–D evidence and the attachment correction. Sales stages ⑭–⑰ remain open. No E access to a VPS, provider, production data or live service.

## Scope and DoD

- [x] Check artifacts and sources, retest quarantine and migration boundaries, verify authorization on async completion and compare the PC and Linux evidence.
- [x] Preserve failures, distinguish reported field measurements from independent checks and document the outstanding holds in the [Korean summary](../user/WI-20261225-ATS-006-summary.md).

## Reference documents

[Handoff](WI-20261225-ATS-006-handoff.md) · .claude/config/context-injection-rules.json · cr, independent quality and privacy review, required tiers 0 and 1.

| Tier | Context and purpose |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, code, records and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md for privacy and release limits |
| 2 | [Current entry](../../docs/index.md#current-decision-entry), [operations](../../docs/current-operations.md), [REQ001](../user/REQ-20261225-ATS-001.md), [WI069](../user/WI-20261223-ATS-069-summary.md), WI002–005 below, [receiver test](../../scripts/deployment/b2_evening_live/test_recovery.py) and [filter](../../src/main/java/com/atstudio/atstudio/security/JwtAuthenticationFilter.java#L121) |

## Independent evidence and commands

Windows, local Python and Java 17.0.12. `git status --short --branch`, `git rev-parse HEAD` and `git diff -- src` established main 7ab758e3d361ba9380b05c51128b60ada5eca813 with pre-existing unrelated work plus the B filter and test edits. No staging, commit or shared build. Counts below overlap the source packs and each other.

### A and C · recovery and migration

- [WI002](WI-20261225-ATS-002-evidence-pack.md) records the MA's same-VPS quarantine of the December 23 point in 278 s. 425 assembled entries, including 423 media entries with marker, SQL and exclusions. Parsing gave 52 tables, 3,007 rows, 211 tracks and no track 221. Reference coverage used the current database. No import or recovered service was observed. `Get-FileHash` matched the receiver and original worker in WI002. Running `continue_server.worker_bytes` on that local worker reproduced the MA's extended worker SHA-256 eb5139bf5577f018758555e13044cb646445362ec0bf4932966ffeeb34f4696f. E retested the synthetic restic path, including stale exclusion rejection.
- [WI004](WI-20261225-ATS-004-evidence-pack.md) used disposable SQL instances. [Projection checks](../../scripts/sales_migration/project.py#L221) reconcile 12 copied tables, 48 empty exclusions and two special tables. [Closure assertions](../../scripts/sales_migration/check_closure.py#L181) check retained admin-only records and counters, repeated transfer refusal and preservation of new plays. The separate additive migration retained unrelated paid users. E reran the file, record, ledger, SQL and orphan checks. No independent second MySQL run or production transfer.
- The following replay passed 11 cases, including one combined restore and ten boundary tests in 32.656 seconds. Only scratch paths changed.

~~~powershell
@'
from pathlib import Path
import sys, tempfile, unittest
sys.path[:0]=["scripts/deployment/b2_evening_live","scripts/validation/synthetic-full-restore"]
import test_recovery as a, test_rehearse_b2_erasure as c, test_b2_ledger_roundtrip as x
with tempfile.TemporaryDirectory(prefix="wi006-") as base:
    root=Path(base).resolve()
    a.SCRATCH=root/'a'
    x.trial.BASE=root/'c'
    tests=unittest.TestSuite(unittest.TestLoader().loadTestsFromModule(m) for m in (a,c,x))
    result=unittest.TextTestRunner(verbosity=2).run(tests)
assert not root.exists() and result.wasSuccessful() and not result.skipped
print("PASS temp disposed",result.testsRun)
'@ | python -I -S -B -
~~~

### B · integrated candidate

[WI003](WI-20261225-ATS-003-evidence-pack.md) owns the two Java edits and [four reproduction helpers](../../scripts/validation/integrated_13r/). Local W denotes build/WI-20261225-ATS-003. The failed 32 KiB transfer in W/repro.log shows AuthorizationDeniedException and IncompleteRead. W/reprofix.log reports no captured exception marker, W/localfix.log records the full Windows direct completion. At WI003 handoff, the retained windows.py had received offline checks only. MA subsequently tested that wrapper as recorded below. E parsed the three Python helpers with ast.parse and compared isolated.gradle with W/repair.gradle after newline and trailing whitespace normalization.

- E read W/90d4188fba*.zip using Python zipfile. The 72,321,127-byte archive matched WI003's SHA-256, 172 entries passed CRC, and load.py matched the retained [workload](../../scripts/validation/integrated_13r/load.py). The manifest matched 40e6d829…, all 158 web hashes, the nginx hash, four SQL entries in both ZIP and JAR, and TEST with downloads and checkout disabled. `Get-FileHash` also matched the recorded host controller. Bundle app 65f4de78… equaled W/repair/libs and its class entries matched W/repair/classes/java/main. E parsed 18 repair XML reports with ElementTree, 110 tests, no errors, failures or skips.
- [SecurityConfig](../../src/main/java/com/atstudio/atstudio/config/SecurityConfig.java#L131) and [company controller](../../src/main/java/com/atstudio/atstudio/controller/CompanyCertificationController.java#L98) require ADMIN for the document GET. [QuestionService](../../src/main/java/com/atstudio/atstudio/service/QuestionService.java#L198) checks visibility before accessing attachment storage. For private questions only the owner and ADMIN qualify. The new request-local persistence is conditional on a verified token, either numeric GET route and absence of the B2 marker. No change to deployed B2 or original download access was required.
- E reran 16 JUnit cases from JwtAuthenticationFilterTest and QuestionServiceTest.DownloadAttachment. The separate MockMvc check below used the actual filter chain and two controllers with synthetic principals and mocked token, account and file services. Three authorized async responses matched all 28,672 bytes without session or cookie. Anonymous and expired requests returned 401 on both paths. An ordinary member received 403 for the corporate document. Only the administrator reached that service. The private non-owner rejection also appears in WI003's independent HTTP workload.
- The MA reported Linux nginx 1.24 on the isolated VPS. E checked the [assertions](../../scripts/validation/integrated_13r/load.py#L102) against both reported windows. Six requests per wave for 12 and 60 waves gave 72 and 360 responses, respectively. The p95 values were 104.48 and 57.83 ms. The 13 MiB private attachment and corporate grant audit survived the intervening HOLD mode, which returned 503 on orders. The same binary and database resumed. No previous binary or database rollback was exercised. MA reported status 0, CLEAN, 109.09 s, peak sampled cgroup use 1,529,761,792 bytes, unchanged pilot PIDs and timer hashes, no remaining trial ports, staging, work or locks, and removal of temporary session identities and sockets.
- The pilot site hash reported by MA matched SITE in [continue_route.py](../../scripts/deployment/b2_evening_live/continue_route.py). The MA's separate check on track 32 gave HEAD 405 and GET 403 before and after the trial. The isolated nginx route returned 404 for both test roles. Neither result demonstrates original delivery.

### MA follow-up · retained Windows wrapper

On December 25 at 11:53–11:54 KST, MA ran `python -I -B -u scripts/validation/integrated_13r/windows.py --rehearse` on Windows loopback. The report was exit 0 and CLEAN. The three listeners took 15.904, 0.357 and 15.202 s. The test rejected six attachments, handled a simultaneous 13,632,011-byte multipart upload and two reads, rechecked private access and company audit, matched the 13,631,488 attachment bytes on both integrated starts and cleared refresh state. Unstamped HOLD returned 503 for orders. This repeats the same workload and does not increase coverage counts.

| MA direct Windows repeat | Bytes | p50 / p95 / max ms | Wall seconds |
| --- | ---: | ---: | ---: |
| 72 GETs | 176,864 | 22.59 / 41.11 / 82.40 | 1.504 |
| 360 GETs | 884,320 | 17.54 / 23.01 / 38.13 | 60.018 |

B reported removal of three duplicate JARs totaling 212,484,162 bytes with pinned artifacts and logs retained. The four SQL digests in the Linux bundle also matched the four WI004 migration inputs.

<details>
<summary>Reproduce E's isolated JVM check from the verified build and local test dependencies</summary>

This temporary harness starts no listener. The compiled classes under W must still match the reviewed build. All transient E files were removed on return.

~~~powershell
@'
from pathlib import Path
import tempfile, subprocess as sp, os, zipfile, shutil, hashlib
w=Path("build/WI-20261225-ATS-003/repair").resolve()
jar=next((w/"libs").glob("*.jar"))
assert hashlib.sha256(jar.read_bytes()).hexdigest()=="65f4de7840b6956e7173df53111813de219f275e8287ed69aa85d21b4cd74805"
cache=Path.home()/'.gradle/caches/modules-2/files-2.1'
with tempfile.TemporaryDirectory(prefix='wi006-spring-') as tmp:
    t=Path(tmp)
    deps=t/'lib'; deps.mkdir()
    with zipfile.ZipFile(jar) as j:
        root='BOOT-INF/classes/'
        for n in j.namelist():
            if n.startswith("BOOT-INF/lib/") and n.endswith('.jar'):
                (deps/Path(n).name).write_bytes(j.read(n))
            elif n.startswith(root) and n.endswith('.class'):
                assert (w/'classes/java/main'/n[len(root):]).read_bytes()==j.read(n)
    extra=[p for dep in ['org.mockito','net.bytebuddy','org.objenesis','org.springframework/spring-test','org.springframework.security/spring-security-test','org.junit.platform','org.junit.jupiter','org.apiguardian','org.opentest4j','org.assertj','org.hamcrest'] for p in (cache/dep).rglob('*.jar') if not (deps/p.name).exists()]
    cp=os.pathsep.join(map(str,[t,w/'classes/java/main',w/'classes/java/test',deps/'*',*extra]))
    harness=t/'Independent.java'
    harness.write_text("""
import com.atstudio.atstudio.config.*;
import com.atstudio.atstudio.controller.*;
import com.atstudio.atstudio.dto.question.*;
import com.atstudio.atstudio.dto.certification.*;
import com.atstudio.atstudio.security.*;
import com.atstudio.atstudio.service.*;
import com.atstudio.atstudio.entity.enums.UserRole;
import jakarta.servlet.Filter;
import org.springframework.context.annotation.*;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.mock.web.MockServletContext;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.test.web.servlet.*;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.support.AnnotationConfigWebApplicationContext;
import org.springframework.web.cors.*;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.mockito.Mockito.*;
import static org.junit.platform.engine.discovery.DiscoverySelectors.selectClass;
import org.junit.platform.launcher.core.*;
import org.junit.platform.launcher.listeners.*;
import java.util.*;

public class Independent {
    static final String Q="/api/questions/17/attachments/4", D="/api/company-certifications/7/documents/93";
    static final byte[] body="synthetic text".repeat(2048).getBytes();
    static final CustomUserDetails owner=CustomUserDetails.builder().id(1L).role(UserRole.USER).email("owner@example.invalid").build();
    static final CustomUserDetails admin=CustomUserDetails.builder().id(2L).role(UserRole.ADMIN).email("admin@example.invalid").build();
    @Configuration @EnableWebMvc @Import({SecurityConfig.class, QuestionController.class, CompanyCertificationController.class})
    static class Config {
        @Bean @Primary CorsConfigurationSource corsConfigurationSource(){ return new UrlBasedCorsConfigurationSource(); }
        @Bean AcceptanceHostFilter host(){return new AcceptanceHostFilter(new AcceptanceProperties());}
        @Bean AuthRateLimitFilter rate(){return new AuthRateLimitFilter(new AuthRateLimitProperties(),mock(TrustedClientIdentityResolver.class));}
        @Bean JwtAuthenticationFilter jwt(){
            var jwt=mock(JwtTokenProvider.class);
            var users=mock(CustomUserDetailsService.class);
            for (var user:List.of(owner,admin)) {
                String token=user.getRole().name();
                when(jwt.validateAccessToken(token)).thenReturn(TokenValidationResult.VALID);
                when(jwt.getUserID(token)).thenReturn(user.getId());
                when(users.loadUserById(user.getId())).thenReturn(user);
            }
            when(jwt.validateAccessToken("expired")).thenReturn(TokenValidationResult.EXPIRED);
            return new JwtAuthenticationFilter(jwt,users);
        }
        @Bean QuestionService questions(){
            var s=mock(QuestionService.class);
            for (var user:List.of(owner,admin)) when(s.downloadAttachment(17L,4L,user)).thenReturn(new QuestionAttachmentDownload(new ByteArrayResource(body),"file.txt"));
            return s;
        }
        @Bean CompanyCertificationService docs(){
            var s=mock(CompanyCertificationService.class);
            when(s.downloadDocument(7L,93L,admin)).thenReturn(new CompanyCertificationDocumentDownload(new ByteArrayResource(body),"file.txt"));
            return s;
        }
    }
    public static void main(String[] args) throws Exception {
        String pkg="com.atstudio.atstudio.";
        var request=LauncherDiscoveryRequestBuilder.request().selectors(selectClass(pkg+"security.JwtAuthenticationFilterTest"),selectClass(pkg+"service.QuestionServiceTest$DownloadAttachment")).build();
        var summary=new SummaryGeneratingListener();
        LauncherFactory.create().execute(request,summary);
        var s=summary.getSummary();
        if(s.getTestsSucceededCount()!=s.getTestsFoundCount()||s.getTestsSucceededCount()<12||s.getTotalFailureCount()>0) {
            s.printFailuresTo(new java.io.PrintWriter(System.out,true));
            throw new AssertionError("JUnit");
        }
        System.out.println("PASS JUnit "+s.getTestsSucceededCount());
        try(var c=new AnnotationConfigWebApplicationContext()) {
            c.setServletContext(new MockServletContext());
            c.register(Config.class);
            c.refresh();
            MockMvc mvc=MockMvcBuilders.webAppContextSetup(c).addFilters(c.getBean("springSecurityFilterChain",Filter.class)).build();
            for (String p:List.of(Q,D)) {
                for (String role:List.of("USER","ADMIN")) {
                    var initial=mvc.perform(get(p).header("Authorization","Bearer "+role));
                    if (p.equals(D)&&role.equals("USER")) {
                        initial.andExpect(status().isForbidden()).andExpect(request().asyncNotStarted());
                        continue;
                    }
                    var result=initial.andExpect(request().asyncStarted()).andReturn();
                    if (SecurityContextHolder.getContext().getAuthentication()!=null) throw new AssertionError("initial context");
                    var done=mvc.perform(asyncDispatch(result)).andExpect(status().isOk()).andExpect(content().bytes(body)).andExpect(header().doesNotExist("Set-Cookie")).andReturn();
                    if (done.getRequest().getSession(false)!=null||SecurityContextHolder.getContext().getAuthentication()!=null) throw new AssertionError("leftover auth");
                    System.out.println("PASS ASYNC "+p+" "+role);
                }
                mvc.perform(get(p)).andExpect(status().isUnauthorized()).andExpect(request().asyncNotStarted());
                mvc.perform(get(p).header("Authorization","Bearer expired")).andExpect(status().isUnauthorized()).andExpect(request().asyncNotStarted());
                System.out.println("PASS anonymous and expired "+p);
            }
            verify(c.getBean(CompanyCertificationService.class),only()).downloadDocument(7L,93L,admin);
            System.out.println("PASS company USER denied. ADMIN only service invocation");
        }
    }
}
""",encoding="ascii")
    env={k:v for k,v in os.environ.items() if k.upper() in {'PATH','SYSTEMROOT','WINDIR','USERPROFILE','PROGRAMFILES','APPDATA','LOCALAPPDATA'}}
    env.update(TEMP=tmp,TMP=tmp)
    for args in [['javac','-proc:none','-cp',cp,harness],['java','-Xmx320m','-Djava.io.tmpdir='+tmp,'-cp',cp,'Independent']]:
        result=sp.run(args,env=env,cwd=tmp,capture_output=True,timeout=60)
        print(result.stdout.decode('utf-8','replace')[-1900:],result.stderr.decode('utf-8','replace')[-2300:])
        if result.returncode: break
assert not t.exists() and result.returncode==0
print("PASS temporary files disposed")
'@ | python -I -S -B -
~~~

</details>

### D · limited PC trial and coverage

- [WI005](WI-20261225-ATS-005-evidence-pack.md) used a separate PC release. `python -B scripts/validation/sales_held_check.py` passed both lines independently. 171 inventoried operations, 132 pricing routes, 37 held operations plus two separate exclusions, 12 PC routes. The earlier 29 ordinary-app workflows are a separate historical result.
- E read only the specified scratch build, four served web files and relevant source files under %TEMP%/ATS005-4f6e6e9e. The PC JAR SHA-256 matched 54bb69d5a4046e73866f8fef63b98394c7851bdae4ce39eedef0011ab78cf14b. Both modified Java sources matched the workspace. Opening both JARs with zipfile and hashing BOOT-INF/classes/com/atstudio/atstudio/security/JwtAuthenticationFilter.class returned 1d15e301de112c6dca56844648daef8e5fb44dbcd0905413241b8af0accc1cd8 for each. All four edge.PINS matched, and seven final JUnit XML reports covered 108 tests with zero errors, failures or skips. The earlier 97 are included. The scratch [offline trial](../../scripts/nhn_mail/trial.py#L23) differed only in its JAR literal after newline normalization.
- WI005 reported one simulated KRW 9,900 order per disposable run and two offline acceptances. E verified the evidence and artifacts without repeating the browser checkout. The workspace offline JAR is 2ebbbb2b…, the [external operator](../../scripts/validation/sales_pc/pc_operator.py#L24) expects b35f382b…, two listed JS assets are absent and [mail](../../scripts/validation/sales_pc/pc_mail.py#L226) still uses SENS. Keep the refusal. Review the exact NHN-capable runner and paired package before an external trial.

## Risks, cleanup and rollback

E created only this pack and its linked summary. Withdraw only these two documents to reverse the E changes. The D agent recorded automatic approval rejection of both scratch cleanup and narrower junction removal. The temporary D directory remained at review time with 193,494,688 bytes excluding linked dependencies. Do not traverse the node_modules junction for cleanup. All E scratch folders were confirmed removed.

The December 23 reservation has a resolved quarantine result. No next backup was scheduled at the reported check. Preserve the 12 GB constraint and January 22 retention review. Independent current exclusions, separate-host recovery, seven days of monitoring and human response, representative load, rollback and customer-approved closure remain open. The NHN billing step, sender, cost and exact runner verification precede any authorized external TEST. WI006 blocks no later item in the current REQ.
