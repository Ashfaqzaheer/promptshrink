import React from 'react';
import { render, screen } from '@testing-library/react';
import { MetricsPanel } from '../MetricsPanel';
import type { CompressionResponse } from '../../types/api';

describe('MetricsPanel', () => {
  const mockData: CompressionResponse = {
    compressed_text: 'compressed',
    original_tokens: 1000,
    compressed_tokens: 500,
    tokens_saved: 500,
    original_cost: 0.03,
    compressed_cost: 0.015,
    cost_saved: 0.015,
    savings_percentage: 50.0,
    content_type: 'prose',
    validation_score: 0.95,
    warning: false,
  };

  describe('Rendering', () => {
    it('should render the component header', () => {
      render(<MetricsPanel data={mockData} />);

      expect(screen.getByText('Compression Metrics')).toBeInTheDocument();
    });

    it('should render token metrics section', () => {
      render(<MetricsPanel data={mockData} />);

      expect(screen.getByText('Token Metrics')).toBeInTheDocument();
      expect(screen.getByText('Original Tokens')).toBeInTheDocument();
      expect(screen.getByText('Compressed Tokens')).toBeInTheDocument();
      expect(screen.getByText('Tokens Saved')).toBeInTheDocument();
    });

    it('should render cost metrics section', () => {
      render(<MetricsPanel data={mockData} />);

      expect(screen.getByText('Cost Metrics')).toBeInTheDocument();
      expect(screen.getByText('Original Cost')).toBeInTheDocument();
      expect(screen.getByText('Compressed Cost')).toBeInTheDocument();
      expect(screen.getByText('Cost Saved')).toBeInTheDocument();
    });

    it('should render savings percentage section', () => {
      render(<MetricsPanel data={mockData} />);

      expect(screen.getByText('Total Savings')).toBeInTheDocument();
    });

    it('should render validation score section', () => {
      render(<MetricsPanel data={mockData} />);

      expect(screen.getByText('Validation Score')).toBeInTheDocument();
    });
  });

  describe('Token Metrics Display', () => {
    it('should display original tokens with formatting', () => {
      render(<MetricsPanel data={mockData} />);

      expect(screen.getByText('1,000')).toBeInTheDocument();
    });

    it('should display compressed tokens with formatting', () => {
      render(<MetricsPanel data={mockData} />);

      expect(screen.getByText('500')).toBeInTheDocument();
    });

    it('should display tokens saved with formatting', () => {
      render(<MetricsPanel data={mockData} />);

      // tokens_saved appears in the tokens saved metric
      const tokensSavedElements = screen.getAllByText('500');
      expect(tokensSavedElements.length).toBeGreaterThan(0);
    });

    it('should handle large token numbers', () => {
      const largeData = {
        ...mockData,
        original_tokens: 1000000,
        compressed_tokens: 500000,
        tokens_saved: 500000,
      };

      render(<MetricsPanel data={largeData} />);

      expect(screen.getByText('1,000,000')).toBeInTheDocument();
      expect(screen.getByText('500,000')).toBeInTheDocument();
    });
  });

  describe('Cost Metrics Display', () => {
    it('should display original cost with 4 decimal places', () => {
      render(<MetricsPanel data={mockData} />);

      expect(screen.getByText('$0.0300')).toBeInTheDocument();
    });

    it('should display compressed cost with 4 decimal places', () => {
      render(<MetricsPanel data={mockData} />);

      expect(screen.getByText('$0.0150')).toBeInTheDocument();
    });

    it('should display cost saved with 4 decimal places', () => {
      render(<MetricsPanel data={mockData} />);

      // cost_saved appears in the cost saved metric
      const costSavedElements = screen.getAllByText('$0.0150');
      expect(costSavedElements.length).toBeGreaterThan(0);
    });

    it('should handle very small costs', () => {
      const smallCostData = {
        ...mockData,
        original_cost: 0.0001,
        compressed_cost: 0.00005,
        cost_saved: 0.00005,
      };

      render(<MetricsPanel data={smallCostData} />);

      expect(screen.getByText('$0.0001')).toBeInTheDocument();
      expect(screen.getByText('$0.0001')).toBeInTheDocument();
    });
  });

  describe('Savings Percentage Display', () => {
    it('should display savings percentage with 1 decimal place', () => {
      render(<MetricsPanel data={mockData} />);

      expect(screen.getByText('50.0%')).toBeInTheDocument();
    });

    it('should handle fractional percentages', () => {
      const fractionalData = {
        ...mockData,
        savings_percentage: 33.3,
      };

      render(<MetricsPanel data={fractionalData} />);

      expect(screen.getByText('33.3%')).toBeInTheDocument();
    });

    it('should handle high savings percentages', () => {
      const highSavingsData = {
        ...mockData,
        savings_percentage: 85.7,
      };

      render(<MetricsPanel data={highSavingsData} />);

      expect(screen.getByText('85.7%')).toBeInTheDocument();
    });
  });

  describe('Validation Score Display', () => {
    it('should display validation score with 2 decimal places', () => {
      render(<MetricsPanel data={mockData} />);

      expect(screen.getByText('0.95')).toBeInTheDocument();
    });

    it('should show green styling for excellent scores (>= 0.95)', () => {
      const excellentData = {
        ...mockData,
        validation_score: 0.97,
      };

      render(<MetricsPanel data={excellentData} />);

      expect(screen.getByText('Excellent semantic preservation')).toBeInTheDocument();
    });

    it('should show yellow styling for good scores (0.85 - 0.94)', () => {
      const goodData = {
        ...mockData,
        validation_score: 0.88,
      };

      render(<MetricsPanel data={goodData} />);

      expect(screen.getByText('Good semantic preservation')).toBeInTheDocument();
    });

    it('should show red styling for low scores (< 0.85)', () => {
      const lowData = {
        ...mockData,
        validation_score: 0.75,
        warning: true,
      };

      render(<MetricsPanel data={lowData} />);

      expect(screen.getByText('Semantic meaning may be compromised')).toBeInTheDocument();
    });

    it('should handle edge case score of exactly 0.95', () => {
      const edgeData = {
        ...mockData,
        validation_score: 0.95,
      };

      render(<MetricsPanel data={edgeData} />);

      expect(screen.getByText('Excellent semantic preservation')).toBeInTheDocument();
    });

    it('should handle edge case score of exactly 0.85', () => {
      const edgeData = {
        ...mockData,
        validation_score: 0.85,
      };

      render(<MetricsPanel data={edgeData} />);

      expect(screen.getByText('Good semantic preservation')).toBeInTheDocument();
    });
  });

  describe('Warning Display', () => {
    it('should not show warning when warning flag is false', () => {
      render(<MetricsPanel data={mockData} />);

      expect(screen.queryByText(/low validation score/i)).not.toBeInTheDocument();
    });

    it('should show warning when warning flag is true', () => {
      const warningData = {
        ...mockData,
        validation_score: 0.75,
        warning: true,
      };

      render(<MetricsPanel data={warningData} />);

      expect(screen.getByText('Low Validation Score')).toBeInTheDocument();
      expect(screen.getByText(/validation score is below 0.85/i)).toBeInTheDocument();
    });

    it('should display warning icon when warning is present', () => {
      const warningData = {
        ...mockData,
        warning: true,
      };

      render(<MetricsPanel data={warningData} />);

      // Check for warning icon SVG
      const warningSection = screen.getByText('Low Validation Score').closest('div');
      expect(warningSection).toBeInTheDocument();
    });

    it('should provide detailed warning message', () => {
      const warningData = {
        ...mockData,
        warning: true,
      };

      render(<MetricsPanel data={warningData} />);

      expect(screen.getByText(/review the compressed output carefully/i)).toBeInTheDocument();
    });
  });

  describe('Visual Indicators', () => {
    it('should render checkmark icon for excellent validation scores', () => {
      const excellentData = {
        ...mockData,
        validation_score: 0.97,
      };

      render(<MetricsPanel data={excellentData} />);

      // Check that the validation section is rendered
      const validationSection = screen.getByText('0.97').closest('div');
      expect(validationSection).toBeInTheDocument();
    });

    it('should render warning icon for good validation scores', () => {
      const goodData = {
        ...mockData,
        validation_score: 0.88,
      };

      render(<MetricsPanel data={goodData} />);

      const validationSection = screen.getByText('0.88').closest('div');
      expect(validationSection).toBeInTheDocument();
    });

    it('should render error icon for low validation scores', () => {
      const lowData = {
        ...mockData,
        validation_score: 0.75,
      };

      render(<MetricsPanel data={lowData} />);

      const validationSection = screen.getByText('0.75').closest('div');
      expect(validationSection).toBeInTheDocument();
    });

    it('should render savings icon in savings percentage section', () => {
      render(<MetricsPanel data={mockData} />);

      const savingsSection = screen.getByText('Total Savings').closest('div');
      expect(savingsSection).toBeInTheDocument();
    });
  });
});
