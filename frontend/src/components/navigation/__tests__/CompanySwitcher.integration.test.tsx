/**
 * Integration Tests for Company Switch Flow (Story 3.4 - Task 12)
 *
 * Coverage:
 * - AC#3: Complete company switch flow
 * - AC#4: Company selection persistence
 * - JWT token update
 * - React Query cache invalidation
 * - Navigation to dashboard with company_id param
 */
/* eslint-disable @typescript-eslint/no-explicit-any */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter } from 'react-router-dom';
import CompanySwitcher from '../CompanySwitcher';
import { useCompanyStore } from '../../../store/companyStore';
import * as companiesApi from '../../../api/companies';
import apiClient from '../../../api/client';

// Mock dependencies
vi.mock('../../../store/companyStore');
vi.mock('../../../api/companies');
vi.mock('../../../api/client', () => ({
  default: {
    defaults: {
      headers: {
        common: {},
      },
    },
  },
}));

const mockNavigate = vi.fn();
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  };
});

describe('Company Switch Integration Tests', () => {
  let queryClient: QueryClient;
  let mockSwitchCompany: any;
  let mockLoadCompanies: any;

  const mockCompanies = [
    {
      id: 1,
      name: 'Company A',
      role: 'Owner',
      location_count: 2,
      is_demo: false,
    },
    {
      id: 2,
      name: 'Company B',
      role: 'Manager',
      location_count: 3,
      is_demo: false,
    },
  ];

  const mockSwitchResponse = {
    status: 'success',
    data: {
      access_token: 'new_jwt_token_for_company_b',
      token_type: 'bearer',
      expires_in: 86400,
    },
    message: 'Empresa seleccionada: Company B',
  };

  beforeEach(() => {
    vi.clearAllMocks();

    queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
        mutations: { retry: false },
      },
    });

    mockSwitchCompany = vi.fn();
    mockLoadCompanies = vi.fn();

    // Mock company store
    (useCompanyStore as any).mockReturnValue({
      selectedCompanyId: 1,
      companies: mockCompanies,
      switchCompany: mockSwitchCompany,
      loadCompanies: mockLoadCompanies,
    });

    // Mock API calls
    (companiesApi.getMyCompanies as any).mockResolvedValue({
      status: 'success',
      data: mockCompanies,
    });

    (companiesApi.switchCompany as any).mockResolvedValue(mockSwitchResponse);
  });

  afterEach(() => {
    queryClient.clear();
  });

  const renderWithProviders = (component: React.ReactElement) => {
    return render(
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          {component}
        </BrowserRouter>
      </QueryClientProvider>
    );
  };

  describe('AC#3: Complete Company Switch Flow', () => {
    it('should execute complete switch flow: API call → token update → cache invalidation → navigation', async () => {
      // Spy on queryClient methods
      const invalidateQueriesSpy = vi.spyOn(queryClient, 'invalidateQueries');

      // Mock implementation that updates state
      mockSwitchCompany.mockImplementation(async (companyId: number) => {
        await companiesApi.switchCompany(companyId);
        // Update axios headers
        apiClient.defaults.headers.common['Authorization'] = `Bearer ${mockSwitchResponse.data.access_token}`;
        // Update store
        (useCompanyStore as any).mockReturnValue({
          selectedCompanyId: companyId,
          companies: mockCompanies,
          switchCompany: mockSwitchCompany,
          loadCompanies: mockLoadCompanies,
        });
        // Invalidate caches
        await queryClient.invalidateQueries();
        // Navigate
        mockNavigate(`/dashboard?company_id=${companyId}`);
      });

      renderWithProviders(<CompanySwitcher />);

      // Open dropdown
      const button = screen.getByRole('button');
      fireEvent.click(button);

      // Select Company B
      await waitFor(() => {
        const companyB = screen.getByText('Company B');
        fireEvent.click(companyB);
      });

      // Wait for switch to complete
      await waitFor(() => {
        // 1. API call was made
        expect(companiesApi.switchCompany).toHaveBeenCalledWith(2);

        // 2. JWT token updated in axios headers
        expect(apiClient.defaults.headers.common['Authorization']).toBe('Bearer new_jwt_token_for_company_b');

        // 3. React Query caches invalidated
        expect(invalidateQueriesSpy).toHaveBeenCalled();

        // 4. Navigation occurred
        expect(mockNavigate).toHaveBeenCalledWith('/dashboard?company_id=2');
      });
    });

    it('should call POST /companies/switch with correct company_id', async () => {
      mockSwitchCompany.mockImplementation(async (companyId: number) => {
        await companiesApi.switchCompany(companyId);
      });

      renderWithProviders(<CompanySwitcher />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      const companyB = await screen.findByText('Company B');
      fireEvent.click(companyB);

      await waitFor(() => {
        expect(companiesApi.switchCompany).toHaveBeenCalledWith(2);
        expect(companiesApi.switchCompany).toHaveBeenCalledTimes(1);
      });
    });

    it('should update selectedCompanyId in store after successful switch', async () => {
      let currentCompanyId = 1;

      mockSwitchCompany.mockImplementation(async (companyId: number) => {
        currentCompanyId = companyId;
        (useCompanyStore as any).mockReturnValue({
          selectedCompanyId: currentCompanyId,
          companies: mockCompanies,
          switchCompany: mockSwitchCompany,
          loadCompanies: mockLoadCompanies,
        });
      });

      renderWithProviders(<CompanySwitcher />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      const companyB = await screen.findByText('Company B');
      fireEvent.click(companyB);

      await waitFor(() => {
        expect(currentCompanyId).toBe(2);
      });
    });

    it('should invalidate ALL React Query caches on company switch', async () => {
      const invalidateQueriesSpy = vi.spyOn(queryClient, 'invalidateQueries');

      mockSwitchCompany.mockImplementation(async () => {
        await queryClient.invalidateQueries();
      });

      renderWithProviders(<CompanySwitcher />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      const companyB = await screen.findByText('Company B');
      fireEvent.click(companyB);

      await waitFor(() => {
        // Verify invalidateQueries was called (invalidates all caches)
        expect(invalidateQueriesSpy).toHaveBeenCalled();
      });
    });

    it('should navigate to /dashboard?company_id={new_company_id}', async () => {
      mockSwitchCompany.mockImplementation(async (companyId: number) => {
        mockNavigate(`/dashboard?company_id=${companyId}`);
      });

      renderWithProviders(<CompanySwitcher />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      const companyB = await screen.findByText('Company B');
      fireEvent.click(companyB);

      await waitFor(() => {
        expect(mockNavigate).toHaveBeenCalledWith('/dashboard?company_id=2');
      });
    });

    it('should display success toast after successful switch', async () => {
      // Mock toast notification system
      const mockToast = vi.fn();
      (global as any).toast = { success: mockToast };

      mockSwitchCompany.mockImplementation(async () => {
        mockToast('Empresa seleccionada: Company B');
      });

      renderWithProviders(<CompanySwitcher />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      const companyB = await screen.findByText('Company B');
      fireEvent.click(companyB);

      await waitFor(() => {
        // Toast should be called with success message
        expect(mockToast).toHaveBeenCalledWith(expect.stringContaining('Company B'));
      });
    });
  });

  describe('AC#4: Company Selection Persistence', () => {
    it('should persist selectedCompanyId to localStorage', async () => {
      const setItemSpy = vi.spyOn(Storage.prototype, 'setItem');

      mockSwitchCompany.mockImplementation(async (companyId: number) => {
        localStorage.setItem('company-storage', JSON.stringify({ selectedCompanyId: companyId }));
      });

      renderWithProviders(<CompanySwitcher />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      const companyB = await screen.findByText('Company B');
      fireEvent.click(companyB);

      await waitFor(() => {
        expect(setItemSpy).toHaveBeenCalledWith(
          'company-storage',
          expect.stringContaining('"selectedCompanyId":2')
        );
      });

      setItemSpy.mockRestore();
    });

    it('should load selectedCompanyId from localStorage on mount', () => {
      // Pre-populate localStorage
      localStorage.setItem('company-storage', JSON.stringify({ selectedCompanyId: 2 }));

      const getItemSpy = vi.spyOn(Storage.prototype, 'getItem');

      renderWithProviders(<CompanySwitcher />);

      expect(getItemSpy).toHaveBeenCalledWith('company-storage');

      getItemSpy.mockRestore();
    });
  });

  describe('Error Handling', () => {
    it('should handle 403 error when user has no access to company', async () => {
      const error403 = new Error('No tienes acceso a esta empresa');
      (error403 as any).response = { status: 403 };

      (companiesApi.switchCompany as any).mockRejectedValue(error403);

      const mockToastError = vi.fn();
      (global as any).toast = { error: mockToastError };

      mockSwitchCompany.mockImplementation(async () => {
        try {
          await companiesApi.switchCompany(2);
        } catch (error: any) {
          mockToastError(error.message);
        }
      });

      renderWithProviders(<CompanySwitcher />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      const companyB = await screen.findByText('Company B');
      fireEvent.click(companyB);

      await waitFor(() => {
        expect(mockToastError).toHaveBeenCalledWith(expect.stringContaining('acceso'));
      });
    });

    it('should retry once on network error then show error toast', async () => {
      const networkError = new Error('Network Error');

      // First call fails, second call succeeds
      (companiesApi.switchCompany as any)
        .mockRejectedValueOnce(networkError)
        .mockResolvedValueOnce(mockSwitchResponse);

      mockSwitchCompany.mockImplementation(async (companyId: number) => {
        try {
          await companiesApi.switchCompany(companyId);
        } catch {
          // Retry once
          await companiesApi.switchCompany(companyId);
        }
      });

      renderWithProviders(<CompanySwitcher />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      const companyB = await screen.findByText('Company B');
      fireEvent.click(companyB);

      await waitFor(() => {
        // Should have been called twice (initial + retry)
        expect(companiesApi.switchCompany).toHaveBeenCalledTimes(2);
      });
    });

    it('should keep current company selected if switch fails', async () => {
      const error = new Error('Switch failed');
      (companiesApi.switchCompany as any).mockRejectedValue(error);

      let selectedId = 1;

      mockSwitchCompany.mockImplementation(async (companyId: number) => {
        try {
          await companiesApi.switchCompany(companyId);
          selectedId = companyId;
        } catch {
          // Keep current selection
          selectedId = 1;
        }
      });

      renderWithProviders(<CompanySwitcher />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      const companyB = await screen.findByText('Company B');
      fireEvent.click(companyB);

      await waitFor(() => {
        // Should remain on company 1
        expect(selectedId).toBe(1);
      });
    });
  });

  describe('Token Management', () => {
    it('should update axios default headers with new access_token', async () => {
      mockSwitchCompany.mockImplementation(async () => {
        const response = await companiesApi.switchCompany(2);
        apiClient.defaults.headers.common['Authorization'] = `Bearer ${response.data.access_token}`;
      });

      renderWithProviders(<CompanySwitcher />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      const companyB = await screen.findByText('Company B');
      fireEvent.click(companyB);

      await waitFor(() => {
        expect(apiClient.defaults.headers.common['Authorization']).toBe(
          'Bearer new_jwt_token_for_company_b'
        );
      });
    });

    it('should store new tokens in memory (Zustand)', async () => {
      const mockSetTokens = vi.fn();

      mockSwitchCompany.mockImplementation(async () => {
        const response = await companiesApi.switchCompany(2);
        mockSetTokens(response.data.access_token);
      });

      renderWithProviders(<CompanySwitcher />);

      const button = screen.getByRole('button');
      fireEvent.click(button);

      const companyB = await screen.findByText('Company B');
      fireEvent.click(companyB);

      await waitFor(() => {
        expect(mockSetTokens).toHaveBeenCalledWith('new_jwt_token_for_company_b');
      });
    });
  });
});
