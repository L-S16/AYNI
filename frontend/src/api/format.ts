/**
 * Format Detection API Client
 * Story 4.3 - Task 7: Frontend format detection integration
 */

import { apiClient } from './client';

export interface FormatDetectionRequest {
  sample_data: Record<string, string>[];
  column_name: string;
}

export interface SampleParseResult {
  original: string;
  parsed: number | string | null;
  success: boolean;
}

export interface FormatWarning {
  type: string;
  column: string;
  rows?: number[];  // Optional - client-side detection doesn't provide row numbers
  message: string;
}

export type ConfidenceLevel = 'HIGH' | 'MEDIUM' | 'LOW';

export interface FormatDetectionResponse {
  number_format: string;
  number_confidence: ConfidenceLevel;
  date_format: string;
  date_confidence: ConfidenceLevel;
  sample_parses: SampleParseResult[];
  warnings: FormatWarning[];
}

/**
 * Detect number and date formats from CSV sample data
 *
 * @param sampleData - Array of row objects (up to 100 rows)
 * @param columnName - Name of the column to analyze
 * @returns Format detection results with confidence levels and preview
 */
export const detectFormat = async (
  sampleData: Record<string, string>[],
  columnName: string
): Promise<FormatDetectionResponse> => {
  const response = await apiClient.post<{ data: FormatDetectionResponse }>(
    '/data/detect-format',
    {
      sample_data: sampleData,
      column_name: columnName,
    }
  );
  return response.data.data;
};

export interface ReparseRequest {
  sample_values: string[];
  number_format: string;
  date_format: string;
  data_type: string;
}

export interface ReparseResponse {
  sample_parses: SampleParseResult[];
}

/**
 * Re-parse sample values with specified format settings
 *
 * @param sampleValues - Original sample values to reparse
 * @param numberFormat - Number format to use: 'chilean' or 'us'
 * @param dateFormat - Date format to use: 'DD/MM/YYYY', 'YYYY-MM-DD', or 'MM/DD/YYYY'
 * @param dataType - Data type hint: 'number', 'integer', 'date', or 'text'
 * @returns Reparsed results showing how values will be parsed with the new format
 */
export const reparseSamples = async (
  sampleValues: string[],
  numberFormat: string,
  dateFormat: string,
  dataType: string
): Promise<ReparseResponse> => {
  const response = await apiClient.post<{ data: ReparseResponse }>(
    '/data/reparse-samples',
    {
      sample_values: sampleValues,
      number_format: numberFormat,
      date_format: dateFormat,
      data_type: dataType,
    }
  );
  return response.data.data;
};
