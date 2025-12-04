/**
 * Unit tests for FormatOverride component
 * Story 4.3 - Task 7: Format override UI tests
 *
 * NOTE: Format parsing is now done client-side via formatParser utility,
 * so no backend API mocking is needed.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { FormatOverride } from '../FormatOverride';
import type { SampleParseResult } from '../../../api/format';

describe('FormatOverride', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });
  const mockSampleParses: SampleParseResult[] = [
    { original: '1.234,56', parsed: 1234.56, success: true },
    { original: '2.345,67', parsed: 2345.67, success: true },
    { original: '3.456,78', parsed: 3456.78, success: true },
  ];

  const defaultProps = {
    columnName: 'Total',
    detectedNumberFormat: 'chilean',
    detectedDateFormat: 'DD/MM/YYYY',
    numberConfidence: 'high' as const,
    dateConfidence: 'high' as const,
    sampleParses: mockSampleParses,
    onFormatChange: vi.fn(),
  };

  it('renders column name and detected formats', () => {
    render(<FormatOverride {...defaultProps} />);

    expect(screen.getByText('Format Settings: Total')).toBeInTheDocument();
    expect(screen.getByText('Detected formats based on sample data analysis')).toBeInTheDocument();
  });

  it('displays high confidence badges correctly', () => {
    render(<FormatOverride {...defaultProps} />);

    const badges = screen.getAllByText('high');
    expect(badges).toHaveLength(2); // One for number, one for date
  });

  it('displays low confidence warning', () => {
    render(
      <FormatOverride
        {...defaultProps}
        numberConfidence="low"
        dateConfidence="low"
      />
    );

    expect(screen.getByText('Low confidence')).toBeInTheDocument();
  });

  it('renders number format dropdown with correct options', () => {
    render(<FormatOverride {...defaultProps} />);

    const numberSelect = screen.getAllByRole('combobox')[0];
    expect(numberSelect).toHaveValue('chilean');

    fireEvent.click(numberSelect);
    expect(screen.getByText(/Chilean \(1\.234,56\)/)).toBeInTheDocument();
    expect(screen.getByText(/US \(1,234\.56\)/)).toBeInTheDocument();
  });

  it('renders date format dropdown with correct options', () => {
    render(<FormatOverride {...defaultProps} />);

    const dateSelect = screen.getAllByRole('combobox')[1];
    expect(dateSelect).toHaveValue('DD/MM/YYYY');
  });

  it('calls onFormatChange when number format is changed', () => {
    const onFormatChange = vi.fn();
    render(<FormatOverride {...defaultProps} onFormatChange={onFormatChange} />);

    const numberSelect = screen.getAllByRole('combobox')[0];
    fireEvent.change(numberSelect, { target: { value: 'us' } });

    expect(onFormatChange).toHaveBeenCalledWith('us', 'DD/MM/YYYY');
  });

  it('calls onFormatChange when date format is changed', () => {
    const onFormatChange = vi.fn();
    render(<FormatOverride {...defaultProps} onFormatChange={onFormatChange} />);

    const dateSelect = screen.getAllByRole('combobox')[1];
    fireEvent.change(dateSelect, { target: { value: 'YYYY-MM-DD' } });

    expect(onFormatChange).toHaveBeenCalledWith('chilean', 'YYYY-MM-DD');
  });

  it('displays sample parse preview with success indicators', () => {
    render(<FormatOverride {...defaultProps} />);

    expect(screen.getByText('1.234,56')).toBeInTheDocument();
    expect(screen.getByText('1234.56')).toBeInTheDocument();
    expect(screen.getByText('2.345,67')).toBeInTheDocument();
    expect(screen.getByText('2345.67')).toBeInTheDocument();
  });

  it('displays failed parse indicators', () => {
    const failedParses: SampleParseResult[] = [
      { original: 'invalid', parsed: null, success: false },
      { original: '1.234,56', parsed: 1234.56, success: true },
    ];

    render(<FormatOverride {...defaultProps} sampleParses={failedParses} />);

    expect(screen.getByText('invalid')).toBeInTheDocument();
    expect(screen.getByText('Parse failed')).toBeInTheDocument();
    expect(
      screen.getByText(/Some values could not be parsed/)
    ).toBeInTheDocument();
  });

  it('limits preview to 5 samples', () => {
    const manySamples: SampleParseResult[] = Array.from({ length: 10 }, (_, i) => ({
      original: `${i}.234,56`,
      parsed: i * 1000 + 234.56,
      success: true,
    }));

    render(<FormatOverride {...defaultProps} sampleParses={manySamples} />);

    // Should only show first 5
    expect(screen.getByText('0.234,56')).toBeInTheDocument();
    expect(screen.getByText('4.234,56')).toBeInTheDocument();
    expect(screen.queryByText('5.234,56')).not.toBeInTheDocument();
  });

  it('does not show preview when no samples provided', () => {
    render(<FormatOverride {...defaultProps} sampleParses={[]} />);

    expect(screen.queryByText('Preview (first 5 samples)')).not.toBeInTheDocument();
  });

  it('updates selected formats when props change', () => {
    const { rerender } = render(<FormatOverride {...defaultProps} />);

    const numberSelect = screen.getAllByRole('combobox')[0] as HTMLSelectElement;
    expect(numberSelect.value).toBe('chilean');

    rerender(
      <FormatOverride {...defaultProps} detectedNumberFormat="us" />
    );

    expect(numberSelect.value).toBe('us');
  });

  describe('dataType-based format filtering', () => {
    it('shows both format sections when dataType is undefined', () => {
      render(<FormatOverride {...defaultProps} />);

      expect(screen.getByText('Number Format')).toBeInTheDocument();
      expect(screen.getByText('Date Format')).toBeInTheDocument();
      expect(screen.getAllByRole('combobox')).toHaveLength(2);
    });

    it('shows only number format when dataType is "number"', () => {
      render(<FormatOverride {...defaultProps} dataType="number" />);

      expect(screen.getByText('Number Format')).toBeInTheDocument();
      expect(screen.queryByText('Date Format')).not.toBeInTheDocument();
      expect(screen.getAllByRole('combobox')).toHaveLength(1);
    });

    it('shows only number format when dataType is "integer"', () => {
      render(<FormatOverride {...defaultProps} dataType="integer" />);

      expect(screen.getByText('Number Format')).toBeInTheDocument();
      expect(screen.queryByText('Date Format')).not.toBeInTheDocument();
      expect(screen.getAllByRole('combobox')).toHaveLength(1);
    });

    it('shows only date format when dataType is "date"', () => {
      render(<FormatOverride {...defaultProps} dataType="date" />);

      expect(screen.queryByText('Number Format')).not.toBeInTheDocument();
      expect(screen.getByText('Date Format')).toBeInTheDocument();
      expect(screen.getAllByRole('combobox')).toHaveLength(1);
    });

    it('shows both format sections when dataType is "text"', () => {
      render(<FormatOverride {...defaultProps} dataType="text" />);

      expect(screen.getByText('Number Format')).toBeInTheDocument();
      expect(screen.getByText('Date Format')).toBeInTheDocument();
      expect(screen.getAllByRole('combobox')).toHaveLength(2);
    });

    it('shows low confidence warning only for shown format sections', () => {
      // With dataType="number", date confidence low should NOT trigger warning
      render(
        <FormatOverride
          {...defaultProps}
          dataType="number"
          numberConfidence="high"
          dateConfidence="low"
        />
      );

      expect(screen.queryByText('Low confidence')).not.toBeInTheDocument();
    });

    it('shows low confidence warning when the relevant format has low confidence', () => {
      render(
        <FormatOverride
          {...defaultProps}
          dataType="number"
          numberConfidence="low"
          dateConfidence="high"
        />
      );

      expect(screen.getByText('Low confidence')).toBeInTheDocument();
    });
  });
});
