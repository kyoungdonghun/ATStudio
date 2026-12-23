import { storefront } from '@/config/storefront';
import { useEffect } from 'react';
import { Outlet } from 'react-router-dom';
import Header from '@/layouts/Header';
import PlayerBar from '@/layouts/PlayerBar';
import ToastContainer from '@/components/ui/ToastContainer';
import TrialPolicyLinks from '@/components/TrialPolicyLinks';
import {
  audioDownloadsPaused,
  B2_USAGE_NOTICE,
  isB2TestMode,
  isReadOnlyCandidate,
  isIntegratedSales,
} from '@/config/appMode';
import { usePlayerStore } from '@/store/playerStore';
import styles from './MainLayout.module.css';

const SHORTCUT_BLOCKING_TARGETS = [
  'a[href]',
  'area[href]',
  'audio[controls]',
  'button',
  'details',
  'dialog',
  'input',
  'option',
  'select',
  'summary',
  'textarea',
  'video[controls]',
  '[contenteditable]:not([contenteditable="false"])',
  '[tabindex]:not([tabindex="-1"])',
  '[role="alertdialog"]',
  '[role="application"]',
  '[role="button"]',
  '[role="checkbox"]',
  '[role="combobox"]',
  '[role="dialog"]',
  '[role="grid"]',
  '[role="gridcell"]',
  '[role="link"]',
  '[role="listbox"]',
  '[role="menu"]',
  '[role="menubar"]',
  '[role="menuitem"]',
  '[role="menuitemcheckbox"]',
  '[role="menuitemradio"]',
  '[role="option"]',
  '[role="radio"]',
  '[role="radiogroup"]',
  '[role="scrollbar"]',
  '[role="searchbox"]',
  '[role="slider"]',
  '[role="spinbutton"]',
  '[role="switch"]',
  '[role="tab"]',
  '[role="tablist"]',
  '[role="textbox"]',
  '[role="toolbar"]',
  '[role="tree"]',
  '[role="treegrid"]',
  '[role="treeitem"]',
].join(',');

function shouldIgnorePlaybackShortcut(event: KeyboardEvent): boolean {
  if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) {
    return true;
  }

  return (
    event.target instanceof Element && Boolean(event.target.closest(SHORTCUT_BLOCKING_TARGETS))
  );
}

export default function MainLayout() {
  const trial = isB2TestMode();
  /* Global keyboard shortcuts:
     - Space  → play/pause current track
     - ↑↓     → prev/next (SR-87, delegates to trackListContext) */
  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key !== ' ' && e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return;
      if (shouldIgnorePlaybackShortcut(e)) return;

      // Space → play/pause
      if (e.key === ' ') {
        const store = usePlayerStore.getState();
        if (!store.currentTrack) return;
        e.preventDefault();
        if (store.isPlaying) store.pause();
        else store.resume();
        return;
      }

      const store = usePlayerStore.getState();
      if (store.trackListContext.length === 0) return;

      // If nothing is playing yet, start at the first track on ↓
      if (!store.currentTrack && e.key === 'ArrowDown') {
        e.preventDefault();
        store.play(store.trackListContext[0]);
        return;
      }

      e.preventDefault();
      if (e.key === 'ArrowDown') store.next();
      else store.prev();
    }

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  return (
    <div className={styles.layout}>
      <Header />
      <main className={trial ? styles.trialMain : styles.main}>
        {trial && (
          <p className={styles.trialNotice}>
            <strong>가오픈</strong>{' '}
            {audioDownloadsPaused()
              ? '실제 청구 없이 구독을 체험할 수 있습니다. 음원 다운로드와 신규 라이선스 발급은 일시 중단됩니다.'
              : '실제 청구 없이 구독과 라이선스 발급을 체험할 수 있습니다.'}
            <br />
            {B2_USAGE_NOTICE}
          </p>
        )}
        {storefront && (
          <p className={styles.trialNotice}>
            로컬 판매 시험 · 합성 계정과 음원 전용 · 실제 청구 및 외부 발송 없음
          </p>
        )}
        {!trial && audioDownloadsPaused() && (
          <p className={styles.trialNotice}>
            {isIntegratedSales() && (
              <>
                <strong>판매 통합 시험</strong>회원가입·결제·외부 발송은 중단되어 있습니다.{' '}
                <a href="/sales-lab">주문·동의 시험</a>{' '}
              </>
            )}
            {isReadOnlyCandidate() && (
              <>
                <strong>정식 판매 준비 중</strong>조회만 가능합니다. 회원가입·정보 변경·결제는
                중단되어 있습니다.{' '}
              </>
            )}
            음원 청취는 가능하며 다운로드와 신규 라이선스 발급은 일시 중단됩니다.
          </p>
        )}
        <Outlet />
      </main>
      {trial && (
        <footer className={styles.trialFooter}>
          <TrialPolicyLinks label="사이트 정책 및 사업자 정보" />
        </footer>
      )}
      <PlayerBar />
      <ToastContainer />
    </div>
  );
}
