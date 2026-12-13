import type { PageInfo } from '@/types';
import styles from './Pagination.module.css';

interface PaginationProps {
  pageInfo: PageInfo;
  currentPage: number;
  onPageChange: (page: number) => void;
}

function buildPageRange(page: number, totalPages: number): (number | 'ellipsis')[] {
  const start = Math.max(1, Math.min(page - 2, totalPages - 4));
  const end = Math.min(totalPages, start + 4);
  const result: (number | 'ellipsis')[] = [];
  if (start > 1) result.push(1);
  if (start > 2) result.push('ellipsis');
  for (let i = start; i <= end; i++) result.push(i);
  if (end < totalPages - 1) result.push('ellipsis');
  if (end < totalPages) result.push(totalPages);
  return result;
}

export default function Pagination({ pageInfo, currentPage, onPageChange }: PaginationProps) {
  if (pageInfo.total <= 0 || pageInfo.size <= 0) return null;
  // The API's prev/next flags describe groups of pages, not adjacent pages.
  const totalPages = Math.ceil(pageInfo.total / pageInfo.size);
  const page = Math.max(1, Math.min(currentPage, totalPages));

  return (
    <nav className={styles.pagination} aria-label="페이지 탐색">
      <button
        type="button"
        className={styles.btn}
        disabled={page === 1}
        onClick={() => onPageChange(page - 1)}
        aria-label="이전 페이지"
        title="이전 페이지"
      >
        {'\u2039'}
      </button>

      {buildPageRange(page, totalPages).map((item, idx) =>
        item === 'ellipsis' ? (
          <span key={`e-${idx}`} className={styles.ellipsis}>
            {'\u2026'}
          </span>
        ) : (
          <button
            type="button"
            key={item}
            className={`${styles.btn} ${item === page ? styles.btnActive : ''} ${Math.abs(item - page) > 1 ? styles.distant : ''}`}
            onClick={() => onPageChange(item)}
            aria-label={`${item}페이지`}
            aria-current={item === page ? 'page' : undefined}
          >
            {item}
          </button>
        ),
      )}

      <button
        type="button"
        className={styles.btn}
        disabled={page === totalPages}
        onClick={() => onPageChange(page + 1)}
        aria-label="다음 페이지"
        title="다음 페이지"
      >
        {'\u203A'}
      </button>
    </nav>
  );
}
