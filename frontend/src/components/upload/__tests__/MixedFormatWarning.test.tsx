/**
 * Unit tests for MixedFormatWarning component
 * Story 4.3 - Task 8: Mixed format warning UI tests
 */

import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MixedFormatWarning } from '../MixedFormatWarning';
import type { FormatWarning } from '../../../api/format';

describe('MixedFormatWarning', () => {
  const mockWarning: FormatWarning = {
    type: 'mixed_format',
    column: 'Total',
    rows: [1, 2, 3, 5, 8, 13, 21, 34],
    message: 'Inconsistent number formats detected in column "Total"',
  };

  const defaultProps = {
    warning: mockWarning,
    onAcknowledge: vi.fn(),
    onCancel: vi.fn(),
  };

  it('renders warning header with title', () => {
    render(<MixedFormatWarning {...defaultProps} />);

    expect(screen.getByText('Mixed Format Detected')).toBeInTheDocument();
    expect(screen.getByText('Inconsistent data formatting')).toBeInTheDocument();
  });

  it('displays affected column name', () => {
    render(<MixedFormatWarning {...defaultProps} />);

    expect(screen.getByText('Column affected:')).toBeInTheDocument();
    expect(screen.getByText('Total')).toBeInTheDocument();
  });

  it('displays warning message', () => {
    render(<MixedFormatWarning {...defaultProps} />);

    expect(
      screen.getByText('Inconsistent number formats detected in column "Total"')
    ).toBeInTheDocument();
  });

  it('displays first 5 affected row numbers', () => {
    render(<MixedFormatWarning {...defaultProps} />);

    expect(screen.getByText('Row 1')).toBeInTheDocument();
    expect(screen.getByText('Row 2')).toBeInTheDocument();
    expect(screen.getByText('Row 3')).toBeInTheDocument();
    expect(screen.getByText('Row 5')).toBeInTheDocument();
    expect(screen.getByText('Row 8')).toBeInTheDocument();
  });

  it('shows "and X more rows" message when more than 5 rows', () => {
    render(<MixedFormatWarning {...defaultProps} />);

    expect(screen.getByText('...and 3 more rows')).toBeInTheDocument();
  });

  it('does not show "and more" message when 5 or fewer rows', () => {
    const fewRowsWarning: FormatWarning = {
      ...mockWarning,
      rows: [1, 2, 3],
    };

    render(<MixedFormatWarning {...defaultProps} warning={fewRowsWarning} />);

    expect(screen.queryByText(/and \d+ more rows/)).not.toBeInTheDocument();
  });

  it('displays recommended actions', () => {
    render(<MixedFormatWarning {...defaultProps} />);

    expect(screen.getByText('Recommended Action:')).toBeInTheDocument();
    expect(
      screen.getByText(/Review the source CSV file for formatting inconsistencies/)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Standardize all values in this column to one format/)
    ).toBeInTheDocument();
    expect(screen.getByText(/Re-upload the corrected file/)).toBeInTheDocument();
  });

  it('renders acknowledgment checkbox', () => {
    render(<MixedFormatWarning {...defaultProps} />);

    const checkbox = screen.getByRole('checkbox');
    expect(checkbox).toBeInTheDocument();
    expect(checkbox).not.toBeChecked();
  });

  it('enables Proceed button only when acknowledged', () => {
    render(<MixedFormatWarning {...defaultProps} />);

    const proceedButton = screen.getByText('Proceed Anyway');
    expect(proceedButton).toBeDisabled();

    const checkbox = screen.getByRole('checkbox');
    fireEvent.click(checkbox);

    expect(proceedButton).not.toBeDisabled();
  });

  it('calls onAcknowledge when Proceed button clicked after acknowledgment', () => {
    const onAcknowledge = vi.fn();
    render(<MixedFormatWarning {...defaultProps} onAcknowledge={onAcknowledge} />);

    const checkbox = screen.getByRole('checkbox');
    fireEvent.click(checkbox);

    const proceedButton = screen.getByText('Proceed Anyway');
    fireEvent.click(proceedButton);

    expect(onAcknowledge).toHaveBeenCalledTimes(1);
  });

  it('does not call onAcknowledge when Proceed clicked without acknowledgment', () => {
    const onAcknowledge = vi.fn();
    render(<MixedFormatWarning {...defaultProps} onAcknowledge={onAcknowledge} />);

    const proceedButton = screen.getByText('Proceed Anyway');
    fireEvent.click(proceedButton);

    expect(onAcknowledge).not.toHaveBeenCalled();
  });

  it('calls onCancel when Cancel button clicked', () => {
    const onCancel = vi.fn();
    render(<MixedFormatWarning {...defaultProps} onCancel={onCancel} />);

    const cancelButton = screen.getByText('Cancel Upload');
    fireEvent.click(cancelButton);

    expect(onCancel).toHaveBeenCalledTimes(1);
  });

  it('calls onCancel when close (X) button clicked', () => {
    const onCancel = vi.fn();
    render(<MixedFormatWarning {...defaultProps} onCancel={onCancel} />);

    const closeButton = screen.getByLabelText('Close');
    fireEvent.click(closeButton);

    expect(onCancel).toHaveBeenCalledTimes(1);
  });

  it('displays warning icon', () => {
    render(<MixedFormatWarning {...defaultProps} />);

    // Check for AlertTriangle icon by looking for the SVG element structure
    const warningIcon = document.querySelector('svg');
    expect(warningIcon).toBeInTheDocument();
  });

  it('has amber color scheme for warning severity', () => {
    const { container } = render(<MixedFormatWarning {...defaultProps} />);

    // Check for amber-related classes
    expect(container.querySelector('.bg-amber-50')).toBeInTheDocument();
    expect(container.querySelector('.border-amber-200')).toBeInTheDocument();
  });
});
