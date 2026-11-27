/**
 * KRATOS API Configuration
 * Defaults to port 8001 to prevent collisions with other local servers (e.g. PHP/Laravel on 8000).
 */
export const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8001';
