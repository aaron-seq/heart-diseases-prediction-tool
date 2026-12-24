/**
 * API service for Heart Disease Prediction backend communication.
 */

import axios, { AxiosInstance, AxiosResponse } from 'axios';
import {
  PatientHealthData,
  HeartDiseaseRiskPrediction,
  PredictionRequest,
  APIHealthResponse,
  ModelHealthStatus
} from '../types';

const LOOPBACK_HOSTS = new Set(['localhost', '127.0.0.1', '[::1]']);

function normalizeAPIBaseURL(raw: string | undefined): string {
  const value = (raw ?? '').trim();
  if (value === '') {
    return '';
  }

  let parsed: URL;
  try {
    parsed = new URL(value);
  } catch {
    throw new Error('Invalid VITE_API_BASE_URL: must be an absolute HTTP(S) origin URL.');
  }

  if (parsed.username !== '' || parsed.password !== '') {
    throw new Error('Invalid VITE_API_BASE_URL: embedded credentials are not allowed.');
  }
  if (parsed.search !== '' || parsed.hash !== '') {
    throw new Error('Invalid VITE_API_BASE_URL: query strings and fragments are not allowed.');
  }
  if (parsed.pathname !== '/' && parsed.pathname !== '') {
    throw new Error('Invalid VITE_API_BASE_URL: non-root paths are not allowed.');
  }

  const isLoopback = LOOPBACK_HOSTS.has(parsed.hostname.toLowerCase());
  if (parsed.protocol !== 'https:' && !(parsed.protocol === 'http:' && isLoopback)) {
    throw new Error('Invalid VITE_API_BASE_URL: HTTPS is required for non-loopback hosts.');
  }

  return parsed.origin;
}

function formatErrorDetail(detail: unknown): string {
  if (typeof detail === 'string' && detail.trim() !== '') {
    return detail;
  }
  if (Array.isArray(detail)) {
    const parts = detail
      .map((item) => {
        if (typeof item === 'string') {
          return item.trim();
        }
        if (item && typeof item === 'object') {
          const record = item as Record<string, unknown>;
          const msg = typeof record.msg === 'string' ? record.msg.trim() : '';
          const loc = Array.isArray(record.loc)
            ? record.loc
                .filter((segment) => segment !== 'body' && segment !== null && segment !== undefined)
                .map((segment) => String(segment))
                .join('.')
            : '';
          if (loc && msg) {
            return `${loc}: ${msg}`;
          }
          if (msg) {
            return msg;
          }
        }
        return '';
      })
      .filter((part) => part !== '');
    if (parts.length > 0) {
      return parts.join('; ');
    }
  }
  return 'Unknown server error';
}

class HeartDiseaseAPIService {
  private api: AxiosInstance;
  private readonly baseURL: string;

  constructor() {
    this.baseURL = normalizeAPIBaseURL(import.meta.env.VITE_API_BASE_URL);

    this.api = axios.create({
      baseURL: `${this.baseURL}/api/v1`,
      timeout: 30000, // 30 seconds timeout
      headers: {
        'Content-Type': 'application/json',
      },
    });
  }

  /**
   * Predict heart disease risk for a patient
   */
  async predictHeartDiseaseRisk(
    patientData: PatientHealthData,
    explainPrediction: boolean = false
  ): Promise<HeartDiseaseRiskPrediction> {
    try {
      const requestPayload: PredictionRequest = {
        patient_data: patientData,
        explain_prediction: explainPrediction
      };

      const response: AxiosResponse<HeartDiseaseRiskPrediction> = await this.api.post(
        '/predict',
        requestPayload
      );

      return response.data;
    } catch (error) {
      throw this.handleAPIError(error);
    }
  }

  /**
   * Get API health status
   */
  async getHealthStatus(): Promise<APIHealthResponse> {
    try {
      const response: AxiosResponse<APIHealthResponse> = await this.api.get('/health');
      return response.data;
    } catch (error) {
      throw this.handleAPIError(error);
    }
  }

  /**
   * Get model health status
   */
  async getModelStatus(): Promise<ModelHealthStatus> {
    try {
      const response: AxiosResponse<ModelHealthStatus> = await this.api.get('/model-status');
      return response.data;
    } catch (error) {
      throw this.handleAPIError(error);
    }
  }

  /**
   * Check if API is ready
   */
  async checkReadiness(): Promise<boolean> {
    try {
      const response = await this.api.get('/ready');
      return response.data.ready === true;
    } catch {
      return false;
    }
  }

  /**
   * Trigger model retraining (admin function)
   */
  async retrainModel(): Promise<{ status: string; message: string }> {
    try {
      const response = await this.api.post('/retrain-model');
      return response.data;
    } catch (error) {
      throw this.handleAPIError(error);
    }
  }

  /**
   * Handle API errors consistently
   */
  private handleAPIError(error: unknown): Error {
    if (axios.isAxiosError(error)) {
      if (error.code === 'ECONNABORTED') {
        return new Error('Request timeout. Please check your connection.');
      }
      if (error.response) {
        const status = error.response.status;
        if (status === 503) {
          return new Error('Service temporarily unavailable. Prediction model is not loaded.');
        }
        if (status === 500) {
          return new Error('Internal server error. Please try again later.');
        }
        const data =
          error.response.data && typeof error.response.data === 'object'
            ? (error.response.data as { detail?: unknown; message?: unknown })
            : undefined;
        const message = formatErrorDetail(data?.detail ?? data?.message);
        return new Error(`Server Error (${status}): ${message}`);
      }
      if (error.request) {
        return new Error('Network Error: Unable to connect to the server. Please check your internet connection.');
      }
    }
    return new Error(`Request Error: ${error instanceof Error ? error.message : 'Unknown error'}`);
  }

  /**
   * Get base URL for the API
   */
  getBaseURL(): string {
    return this.baseURL;
  }
}

// Export singleton instance
export const heartDiseaseAPI = new HeartDiseaseAPIService();
export default heartDiseaseAPI;
