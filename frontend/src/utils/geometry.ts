import type { BBoxGeometry } from '@/types/annotation'

/**
 * Calculate bounding box from polygon points
 */
export function calculateBBoxFromPolygon(points: number[][]): BBoxGeometry {
  const xs = points.map((p) => p[0])
  const ys = points.map((p) => p[1])

  const minX = Math.min(...xs)
  const minY = Math.min(...ys)
  const maxX = Math.max(...xs)
  const maxY = Math.max(...ys)

  return {
    x: minX,
    y: minY,
    width: maxX - minX,
    height: maxY - minY,
  }
}

/**
 * Calculate area of polygon
 */
export function calculatePolygonArea(points: number[][]): number {
  let area = 0
  const n = points.length

  for (let i = 0; i < n; i++) {
    const j = (i + 1) % n
    area += points[i][0] * points[j][1]
    area -= points[j][0] * points[i][1]
  }

  return Math.abs(area / 2)
}

/**
 * Check if point is inside polygon
 */
export function isPointInPolygon(point: number[], polygon: number[][]): boolean {
  const x = point[0]
  const y = point[1]
  let inside = false

  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const xi = polygon[i][0]
    const yi = polygon[i][1]
    const xj = polygon[j][0]
    const yj = polygon[j][1]

    const intersect = yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi
    if (intersect) inside = !inside
  }

  return inside
}

/**
 * Check if point is inside bounding box
 */
export function isPointInBBox(point: number[], bbox: BBoxGeometry): boolean {
  const [x, y] = point
  return (
    x >= bbox.x &&
    x <= bbox.x + bbox.width &&
    y >= bbox.y &&
    y <= bbox.y + bbox.height
  )
}

/**
 * Scale coordinates
 */
export function scaleCoordinates(
  coords: number[],
  scaleX: number,
  scaleY: number
): number[] {
  return [coords[0] * scaleX, coords[1] * scaleY]
}

/**
 * Normalize coordinates to [0, 1]
 */
export function normalizeCoordinates(
  coords: number[],
  imageWidth: number,
  imageHeight: number
): number[] {
  return [coords[0] / imageWidth, coords[1] / imageHeight]
}
