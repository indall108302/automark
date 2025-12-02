export type AnnotationType = 'bbox' | 'polygon' | 'keypoints' | 'mask'

export interface BBoxGeometry {
  x: number
  y: number
  width: number
  height: number
}

export interface PolygonGeometry {
  points: number[][] // [[x1, y1], [x2, y2], ...]
}

export interface KeypointsGeometry {
  keypoints: number[][] // [[x1, y1, v1], [x2, y2, v2], ...]
  skeleton?: number[][] // [[kp1_idx, kp2_idx], ...]
}

export interface Annotation {
  id: number
  image_id: number
  label_id?: number
  type: AnnotationType
  geometry: BBoxGeometry | PolygonGeometry | KeypointsGeometry | Record<string, any>
  confidence?: number
  attributes?: Record<string, any>
  source?: string
  notes?: string
  created_at: string
  updated_at?: string
}

export interface CreateAnnotationRequest {
  image_id: number
  label_id?: number
  type: AnnotationType
  geometry: Record<string, any>
  confidence?: number
  attributes?: Record<string, any>
  source?: string
  notes?: string
}
