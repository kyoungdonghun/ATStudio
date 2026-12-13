import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import Pagination from '@/components/ui/Pagination';
import type { PageInfo } from '@/types';

const PAGE_INFO: PageInfo = {
  page: 2,
  size: 10,
  total: 50,
  start: 1,
  end: 3,
  prev: true,
  next: true,
};

describe('Pagination accessibility', () => {
  it('keeps every adjacent page reachable across multiple page groups', () => {
    const onPageChange = vi.fn();
    const element = (page: number) => (
      <Pagination
        pageInfo={{ ...PAGE_INFO, total: 231, page, prev: false, next: false }}
        currentPage={page}
        onPageChange={onPageChange}
      />
    );
    const view = render(element(1));
    for (let page = 1; page <= 24; page++) {
      view.rerender(element(page));
      const buttons = Array.from(view.container.querySelectorAll('button'));
      const numbers = buttons.slice(1, -1).map((button) => Number(button.textContent));
      expect(numbers).toEqual([...new Set(numbers)].sort((a, b) => a - b));
      expect(numbers).toContain(page);
      if (page > 1) expect(numbers).toContain(page - 1);
      if (page < 24) expect(numbers).toContain(page + 1);
      expect(buttons[0]?.disabled).toBe(page === 1);
      expect(buttons[buttons.length - 1]?.disabled).toBe(page === 24);
    }
  });

  it.each([
    [2, 1],
    [2, 2],
    [6, 2],
    [11, 1],
    [11, 2],
    [11, 10],
    [11, 11],
  ])('navigates by one page for a %i-page list at page %i', (totalPages, page) => {
    const onPageChange = vi.fn();
    const group = {
      ...PAGE_INFO,
      total: totalPages * 10 - 2,
      page,
      start: page > 10 ? 11 : 1,
      end: page > 10 ? 11 : Math.min(totalPages, 10),
      prev: page > 10,
      next: page <= 10 && totalPages > 10,
    };
    render(<Pagination pageInfo={group} currentPage={page} onPageChange={onPageChange} />);
    for (const [name, delta] of [
      ['이전 페이지', -1],
      ['다음 페이지', 1],
    ] as const) {
      const arrow = screen.getByRole('button', { name });
      const target = page + delta;
      if (target < 1 || target > totalPages) {
        expect(arrow).toBeDisabled();
        fireEvent.click(arrow);
        expect(onPageChange).not.toHaveBeenCalled();
      } else {
        fireEvent.click(arrow);
        fireEvent.click(screen.getByRole('button', { name: `${target}페이지` }));
        expect(onPageChange.mock.calls).toEqual([[target], [target]]);
      }
      onPageChange.mockClear();
    }
  });

  it('names navigation controls and identifies the current page', () => {
    const onPageChange = vi.fn();
    render(<Pagination pageInfo={PAGE_INFO} currentPage={2} onPageChange={onPageChange} />);

    expect(screen.getByRole('navigation', { name: '페이지 탐색' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '2페이지' })).toHaveAttribute('aria-current', 'page');
    expect(screen.getByRole('button', { name: '1페이지' })).not.toHaveAttribute('aria-current');

    fireEvent.click(screen.getByRole('button', { name: '이전 페이지' }));
    fireEvent.click(screen.getByRole('button', { name: '다음 페이지' }));

    expect(onPageChange).toHaveBeenNthCalledWith(1, 1);
    expect(onPageChange).toHaveBeenNthCalledWith(2, 3);
  });

  it('does not render navigation for an empty result', () => {
    const { container } = render(
      <Pagination
        pageInfo={{ ...PAGE_INFO, total: 0, prev: false, next: false }}
        currentPage={1}
        onPageChange={vi.fn()}
      />,
    );

    expect(container).toBeEmptyDOMElement();
  });
});
