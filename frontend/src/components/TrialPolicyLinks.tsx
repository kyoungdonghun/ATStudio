import styles from './TrialPolicyLinks.module.css';

export default function TrialPolicyLinks({ label }: { label: string }) {
  return (
    <nav className={styles.links} aria-label={label}>
      <a href="/trial/terms" target="_blank" rel="noopener noreferrer">
        이용약관
      </a>
      <a href="/trial/privacy" target="_blank" rel="noopener noreferrer">
        개인정보처리방침
      </a>
      <a href="/trial/terms#business" target="_blank" rel="noopener noreferrer">
        사업자 정보
      </a>
    </nav>
  );
}
