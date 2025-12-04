/**
 * Format Override Component
 * Story 4.3 - Task 7: Format override UI with live preview
 *
 * Allows users to manually override detected number and date formats
 * with a live preview showing how sample values will be parsed.
 *
 * NOTE: Format parsing is done client-side for instant feedback
 * without requiring backend API calls.
 */

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { AlertCircle, Check, Info } from 'lucide-react';
import type { SampleParseResult } from '../../api/format';
import type { ColumnDataType, ConfidenceLevel } from '../../types/column-mapping';
import {
  parseValues,
  type NumberFormat,
  type DateFormat,
  type DataType,
} from '../../utils/formatParser';

interface FormatOverrideProps {
  columnName: string;
  detectedNumberFormat: string;
  detectedDateFormat: string;
  numberConfidence: ConfidenceLevel;
  dateConfidence: ConfidenceLevel;
  sampleParses: SampleParseResult[];
  onFormatChange: (numberFormat: string, dateFormat: string) => void;
  /** Data type of the mapped column - controls which format options are shown */
  dataType?: ColumnDataType;
}

const NUMBER_FORMATS = [
  { value: 'chilean', label: 'Chilean (1.234,56)', description: 'Period thousands, comma decimal' },
  { value: 'us', label: 'US (1,234.56)', description: 'Comma thousands, period decimal' },
];

const DATE_FORMATS = [
  { value: 'DD/MM/YYYY', label: 'DD/MM/YYYY', description: 'Chilean standard' },
  { value: 'MM/DD/YYYY', label: 'MM/DD/YYYY', description: 'US standard' },
  { value: 'YYYY-MM-DD', label: 'YYYY-MM-DD', description: 'ISO 8601' },
];

const getConfidenceBadgeColor = (confidence: ConfidenceLevel): string => {
  switch (confidence) {
    case 'high':
      return 'bg-green-100 text-green-800 border-green-300';
    case 'medium':
      return 'bg-yellow-100 text-yellow-800 border-yellow-300';
    case 'low':
      return 'bg-red-100 text-red-800 border-red-300';
  }
};

export const FormatOverride: React.FC<FormatOverrideProps> = ({
  columnName,
  detectedNumberFormat,
  detectedDateFormat,
  numberConfidence,
  dateConfidence,
  sampleParses,
  onFormatChange,
  dataType,
}) => {
  const [selectedNumberFormat, setSelectedNumberFormat] = useState(detectedNumberFormat);
  const [selectedDateFormat, setSelectedDateFormat] = useState(detectedDateFormat);
  const [currentSampleParses, setCurrentSampleParses] = useState<SampleParseResult[]>(sampleParses);

  // Store original sample values for reparsing
  const originalValuesRef = useRef<string[]>(sampleParses.map(s => s.original));
  const prevSampleParsesRef = useRef(sampleParses);
  const prevDetectedFormatsRef = useRef({ numberFormat: detectedNumberFormat, dateFormat: detectedDateFormat });

  // Update original values when sampleParses prop changes
  useEffect(() => {
    // Only update if sampleParses actually changed
    if (prevSampleParsesRef.current !== sampleParses) {
      originalValuesRef.current = sampleParses.map(s => s.original);
      // Use setTimeout to avoid synchronous setState in effect
      const timer = setTimeout(() => setCurrentSampleParses(sampleParses), 0);
      prevSampleParsesRef.current = sampleParses;
      return () => clearTimeout(timer);
    }
  }, [sampleParses]);

  useEffect(() => {
    // Only update if detected formats actually changed
    const prev = prevDetectedFormatsRef.current;
    if (prev.numberFormat !== detectedNumberFormat || prev.dateFormat !== detectedDateFormat) {
      // Use setTimeout to avoid synchronous setState in effect
      const timer = setTimeout(() => {
        setSelectedNumberFormat(detectedNumberFormat);
        setSelectedDateFormat(detectedDateFormat);
      }, 0);
      prevDetectedFormatsRef.current = { numberFormat: detectedNumberFormat, dateFormat: detectedDateFormat };
      return () => clearTimeout(timer);
    }
  }, [detectedNumberFormat, detectedDateFormat]);

  // Reparse samples when format changes - CLIENT-SIDE (no backend call)
  const doReparse = useCallback((numberFormat: string, dateFormat: string) => {
    if (originalValuesRef.current.length === 0) return;

    // Use client-side parsing - instant, no API call needed
    const results = parseValues(
      originalValuesRef.current,
      (dataType || 'text') as DataType,
      numberFormat as NumberFormat,
      dateFormat as DateFormat
    );

    setCurrentSampleParses(results);
  }, [dataType]);

  const handleNumberFormatChange = (format: string) => {
    setSelectedNumberFormat(format);
    onFormatChange(format, selectedDateFormat);
    doReparse(format, selectedDateFormat);
  };

  const handleDateFormatChange = (format: string) => {
    setSelectedDateFormat(format);
    onFormatChange(selectedNumberFormat, format);
    doReparse(selectedNumberFormat, format);
  };

  // Determine which format sections to show based on column data type
  // - 'date' columns: show only date format
  // - 'number'/'integer' columns: show only number format
  // - 'text' columns or undefined: show both (might contain either)
  const showNumberFormat = !dataType || dataType === 'number' || dataType === 'integer' || dataType === 'text';
  const showDateFormat = !dataType || dataType === 'date' || dataType === 'text';

  // Only check low confidence for formats that are actually shown
  const hasLowConfidence =
    (showNumberFormat && numberConfidence === 'low') ||
    (showDateFormat && dateConfidence === 'low');

  return (
    <div className="border border-gray-200 rounded-lg p-4 space-y-4 bg-white">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h3 className="text-sm font-semibold text-gray-900">
            Format Settings: {columnName}
          </h3>
          <p className="text-xs text-gray-600 mt-1">
            Detected formats based on sample data analysis
          </p>
        </div>
        {hasLowConfidence && (
          <div className="flex items-center gap-1 text-amber-600 text-xs bg-amber-50 px-2 py-1 rounded">
            <AlertCircle className="w-3 h-3" />
            <span>Low confidence</span>
          </div>
        )}
      </div>

      {/* Number Format - shown for number, integer, and text columns */}
      {showNumberFormat && (
        <div className="space-y-2">
          <div className="flex items-center gap-2">
            <label className="text-sm font-medium text-gray-700">Number Format</label>
            <span
              className={`text-xs px-2 py-0.5 rounded-full border ${getConfidenceBadgeColor(
                numberConfidence
              )}`}
            >
              {numberConfidence}
            </span>
          </div>
          <select
            value={selectedNumberFormat}
            onChange={(e) => handleNumberFormatChange(e.target.value)}
            className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          >
            {NUMBER_FORMATS.map((format) => (
              <option key={format.value} value={format.value}>
                {format.label} - {format.description}
              </option>
            ))}
          </select>
        </div>
      )}

      {/* Date Format - shown for date and text columns */}
      {showDateFormat && (
        <div className="space-y-2">
          <div className="flex items-center gap-2">
            <label className="text-sm font-medium text-gray-700">Date Format</label>
            <span
              className={`text-xs px-2 py-0.5 rounded-full border ${getConfidenceBadgeColor(
                dateConfidence
              )}`}
            >
              {dateConfidence}
            </span>
          </div>
          <select
            value={selectedDateFormat}
            onChange={(e) => handleDateFormatChange(e.target.value)}
            className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          >
            {DATE_FORMATS.map((format) => (
              <option key={format.value} value={format.value}>
                {format.label} - {format.description}
              </option>
            ))}
          </select>
        </div>
      )}

      {/* Sample Preview */}
      {currentSampleParses.length > 0 && (
        <div className="space-y-2">
          <div className="flex items-center gap-1 text-sm font-medium text-gray-700">
            <Info className="w-4 h-4" />
            <span>Preview (first 5 samples)</span>
          </div>
          <div className="bg-gray-50 rounded border border-gray-200 p-3 space-y-1.5">
            {currentSampleParses.slice(0, 5).map((sample, idx) => (
              <div key={idx} className="flex items-center justify-between text-xs">
                <span className="text-gray-600 font-mono truncate max-w-[120px]">
                  {sample.original}
                </span>
                <span className="text-gray-400 mx-2">→</span>
                {sample.success ? (
                  <div className="flex items-center gap-1 text-green-700">
                    <Check className="w-3 h-3" />
                    <span className="font-mono">{sample.parsed}</span>
                  </div>
                ) : (
                  <div className="flex items-center gap-1 text-red-600">
                    <AlertCircle className="w-3 h-3" />
                    <span className="text-xs">Parse failed</span>
                  </div>
                )}
              </div>
            ))}
          </div>
          {currentSampleParses.some((s) => !s.success) && (
            <p className="text-xs text-amber-700 flex items-center gap-1">
              <AlertCircle className="w-3 h-3" />
              Some values could not be parsed. Check your format selection.
            </p>
          )}
        </div>
      )}
    </div>
  );
};
