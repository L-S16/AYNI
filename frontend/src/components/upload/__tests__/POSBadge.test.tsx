/**
 * Unit tests for POSBadge component
 * Story 4-10 - Chilean POS Detection Badge
 */

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import POSBadge from '../POSBadge';
import {
  getPOSDisplayName,
  isKnownChileanPOS,
  getSupportedPOSSystems,
} from '../../../utils/posHelpers';

describe('POSBadge Component', () => {
  describe('Rendering', () => {
    it('renders nothing when posSystem is null', () => {
      const { container } = render(<POSBadge posSystem={null} />);
      expect(container.firstChild).toBeNull();
    });

    it('renders nothing when posSystem is undefined', () => {
      const { container } = render(<POSBadge posSystem={undefined} />);
      expect(container.firstChild).toBeNull();
    });

    it('renders nothing when posSystem is empty string', () => {
      const { container } = render(<POSBadge posSystem="" />);
      expect(container.firstChild).toBeNull();
    });
  });

  describe('Known POS Systems', () => {
    const knownSystems = [
      { value: 'defontana', display: 'Defontana', description: 'Sistema ERP chileno' },
      { value: 'softland', display: 'Softland', description: 'Sistema POS retail chileno' },
      { value: 'nubox', display: 'Nubox', description: 'Facturación electrónica' },
      { value: 'siigo', display: 'Siigo', description: 'POS en la nube' },
    ];

    knownSystems.forEach(({ value, display, description }) => {
      it(`renders ${display} badge with system-specific branding`, () => {
        render(<POSBadge posSystem={value} variant="full" />);

        expect(screen.getByText('POS Chileno Verificado')).toBeInTheDocument();
        expect(screen.getByText(display, { exact: false })).toBeInTheDocument();
        expect(screen.getByText(description)).toBeInTheDocument();
      });

      it(`handles ${display} case-insensitively`, () => {
        render(<POSBadge posSystem={value.toUpperCase()} variant="inline" />);
        expect(screen.getByText(display)).toBeInTheDocument();
      });
    });
  });

  describe('Generic Chilean Format', () => {
    it('renders generic Chilean format badge', () => {
      render(<POSBadge posSystem="generic_chilean" variant="full" />);

      // Look for the h4 header which shows "Formato Chileno"
      const headings = screen.getAllByText('Formato Chileno');
      expect(headings.length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText('Formato chileno detectado')).toBeInTheDocument();
    });

    it('shows generic_chilean as non-verified', () => {
      render(<POSBadge posSystem="generic_chilean" variant="full" />);

      // Generic Chilean should NOT show "POS Chileno Verificado"
      expect(screen.queryByText('POS Chileno Verificado')).not.toBeInTheDocument();
    });
  });

  describe('Unknown POS Systems', () => {
    it('renders unknown POS system with verified styling when isVerified is true', () => {
      render(<POSBadge posSystem="unknown_system" isVerified={true} variant="full" />);

      expect(screen.getByText('POS Chileno Verificado')).toBeInTheDocument();
      expect(screen.getByText('unknown_system', { exact: false })).toBeInTheDocument();
    });

    it('renders unknown POS as generic Chilean when isVerified is false', () => {
      render(<POSBadge posSystem="unknown_system" isVerified={false} variant="full" />);

      // "Formato Chileno" appears multiple times - use getAllByText
      const formatoChileno = screen.getAllByText('Formato Chileno');
      expect(formatoChileno.length).toBeGreaterThanOrEqual(1);
    });
  });

  describe('Variants', () => {
    describe('Full Variant', () => {
      it('renders full variant with all details by default', () => {
        render(<POSBadge posSystem="defontana" variant="full" />);

        expect(screen.getByText('POS Chileno Verificado')).toBeInTheDocument();
        expect(screen.getByText('Defontana', { exact: false })).toBeInTheDocument();
        expect(screen.getByText('Sistema ERP chileno')).toBeInTheDocument();
      });

      it('hides description when showDescription is false', () => {
        render(
          <POSBadge posSystem="defontana" variant="full" showDescription={false} />
        );

        expect(screen.getByText('Defontana', { exact: false })).toBeInTheDocument();
        expect(screen.queryByText('Sistema ERP chileno')).not.toBeInTheDocument();
      });
    });

    describe('Compact Variant', () => {
      it('renders compact variant with display name', () => {
        render(<POSBadge posSystem="softland" variant="compact" />);

        expect(screen.getByText('Softland')).toBeInTheDocument();
        // Compact doesn't show description
        expect(screen.queryByText('Sistema POS retail chileno')).not.toBeInTheDocument();
      });

      it('shows checkmark for verified systems', () => {
        render(<POSBadge posSystem="nubox" variant="compact" />);

        expect(screen.getByText('✓')).toBeInTheDocument();
      });
    });

    describe('Inline Variant', () => {
      it('renders inline variant as a small badge', () => {
        render(<POSBadge posSystem="siigo" variant="inline" />);

        const badge = screen.getByText('Siigo');
        expect(badge).toBeInTheDocument();
        // Verify it's a span element (inline)
        expect(badge.tagName.toLowerCase()).toBe('span');
      });

      it('inline variant has rounded-full class', () => {
        const { container } = render(<POSBadge posSystem="defontana" variant="inline" />);

        const badge = container.querySelector('.rounded-full');
        expect(badge).toBeInTheDocument();
      });
    });
  });

  describe('Sizes', () => {
    it('renders with sm size classes', () => {
      const { container } = render(<POSBadge posSystem="defontana" size="sm" />);

      expect(container.querySelector('.p-2')).toBeInTheDocument();
    });

    it('renders with md size classes (default)', () => {
      const { container } = render(<POSBadge posSystem="defontana" size="md" />);

      expect(container.querySelector('.p-3')).toBeInTheDocument();
    });

    it('renders with lg size classes', () => {
      const { container } = render(<POSBadge posSystem="defontana" size="lg" />);

      expect(container.querySelector('.p-4')).toBeInTheDocument();
    });
  });

  describe('Custom className', () => {
    it('applies custom className to the component', () => {
      const { container } = render(
        <POSBadge posSystem="defontana" className="my-custom-class" />
      );

      expect(container.querySelector('.my-custom-class')).toBeInTheDocument();
    });
  });

  describe('Verified Badge Icon', () => {
    it('shows BadgeCheck icon for verified POS systems', () => {
      const { container } = render(<POSBadge posSystem="defontana" variant="full" />);

      // Check for SVG element (icon is present)
      const svg = container.querySelector('svg');
      expect(svg).toBeInTheDocument();
    });

    it('shows different icon for non-verified generic Chilean', () => {
      const { container } = render(<POSBadge posSystem="generic_chilean" variant="full" />);

      // Should still have an icon (Building2)
      const svg = container.querySelector('svg');
      expect(svg).toBeInTheDocument();
    });
  });
});

describe('getPOSDisplayName Helper', () => {
  it('returns display name for known POS systems', () => {
    expect(getPOSDisplayName('defontana')).toBe('Defontana');
    expect(getPOSDisplayName('softland')).toBe('Softland');
    expect(getPOSDisplayName('nubox')).toBe('Nubox');
    expect(getPOSDisplayName('siigo')).toBe('Siigo');
    expect(getPOSDisplayName('generic_chilean')).toBe('Formato Chileno');
  });

  it('returns dash for null or undefined', () => {
    expect(getPOSDisplayName(null)).toBe('-');
    expect(getPOSDisplayName(undefined)).toBe('-');
  });

  it('returns original value for unknown systems', () => {
    expect(getPOSDisplayName('unknown_system')).toBe('unknown_system');
    expect(getPOSDisplayName('custom_pos')).toBe('custom_pos');
  });

  it('handles case-insensitively', () => {
    expect(getPOSDisplayName('DEFONTANA')).toBe('Defontana');
    expect(getPOSDisplayName('SOFTLAND')).toBe('Softland');
    expect(getPOSDisplayName('Nubox')).toBe('Nubox');
  });

  it('handles whitespace', () => {
    expect(getPOSDisplayName('  defontana  ')).toBe('Defontana');
    expect(getPOSDisplayName(' softland ')).toBe('Softland');
  });
});

describe('isKnownChileanPOS Helper', () => {
  it('returns true for known Chilean POS systems', () => {
    expect(isKnownChileanPOS('defontana')).toBe(true);
    expect(isKnownChileanPOS('softland')).toBe(true);
    expect(isKnownChileanPOS('nubox')).toBe(true);
    expect(isKnownChileanPOS('siigo')).toBe(true);
  });

  it('returns false for generic_chilean', () => {
    expect(isKnownChileanPOS('generic_chilean')).toBe(false);
  });

  it('returns false for null/undefined', () => {
    expect(isKnownChileanPOS(null)).toBe(false);
    expect(isKnownChileanPOS(undefined)).toBe(false);
  });

  it('returns false for unknown systems', () => {
    expect(isKnownChileanPOS('unknown')).toBe(false);
    expect(isKnownChileanPOS('custom_pos')).toBe(false);
  });

  it('handles case-insensitively', () => {
    expect(isKnownChileanPOS('DEFONTANA')).toBe(true);
    expect(isKnownChileanPOS('SOFTLAND')).toBe(true);
    expect(isKnownChileanPOS('GENERIC_CHILEAN')).toBe(false);
  });
});

describe('getSupportedPOSSystems Helper', () => {
  it('returns array of supported POS systems', () => {
    const systems = getSupportedPOSSystems();

    expect(systems).toBeInstanceOf(Array);
    expect(systems.length).toBe(4);
  });

  it('includes all known POS systems except generic_chilean', () => {
    const systems = getSupportedPOSSystems();
    const values = systems.map((s) => s.value);

    expect(values).toContain('defontana');
    expect(values).toContain('softland');
    expect(values).toContain('nubox');
    expect(values).toContain('siigo');
    expect(values).not.toContain('generic_chilean');
  });

  it('has value and label properties for each system', () => {
    const systems = getSupportedPOSSystems();

    systems.forEach((system) => {
      expect(system).toHaveProperty('value');
      expect(system).toHaveProperty('label');
      expect(typeof system.value).toBe('string');
      expect(typeof system.label).toBe('string');
    });
  });

  it('returns correct labels for each system', () => {
    const systems = getSupportedPOSSystems();
    const systemMap = new Map(systems.map((s) => [s.value, s.label]));

    expect(systemMap.get('defontana')).toBe('Defontana');
    expect(systemMap.get('softland')).toBe('Softland');
    expect(systemMap.get('nubox')).toBe('Nubox');
    expect(systemMap.get('siigo')).toBe('Siigo');
  });
});
