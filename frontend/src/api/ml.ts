import { post } from './client';

export interface Point {
  x: number;
  y: number;
  label: number;
}

export interface Box {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

export interface PredictRequest {
  image_id: number;
  model_id: number;
  points?: Point[];
  boxes?: Box[];
  text_prompt?: string;
  use_previous_logits?: boolean;
}

export interface PredictResponse {
  mask_polygon: number[][];
  confidence: number;
}

export interface TrackRequest {
  dataset_id: number;
  model_id: number;
  prompts: any[];
  start_frame_idx?: number;
  max_frame_num_to_track?: number;
}

export const mlApi = {
  predict: (data: PredictRequest) => 
    post<PredictResponse>('/ml/predict', data),
    
  track: (data: TrackRequest) => 
    post<{ job_id: number; message: string }>('/ml/track', data),
};


import { get } from './client';

export interface MLModel {
  id: number;
  name: string;
  display_name: string;
  model_type: string;
  framework: string;
  version?: string;
  is_active: boolean;
}

export const modelsAPI = {
  getAll: (model_type?: string) => 
    get<MLModel[]>(`/ml-models/${model_type ? '?model_type='+model_type : ''}`),
    
  exportNetwork: (modelId: number, targetUrl: string) => 
    post<{ message: string }>(`/ml-models/${modelId}/export-network`, { target_url: targetUrl }),
};
