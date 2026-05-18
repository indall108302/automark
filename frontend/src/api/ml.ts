import apiClient from './client';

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

import { post } from './client';

export const mlApi = {
  predict: (data: PredictRequest) => 
    post<PredictResponse>('/ml/predict', data),
    
  track: (data: TrackRequest) => 
    post<{ job_id: number; message: string }>('/ml/track', data),
};
