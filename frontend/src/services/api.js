const API_BASE_URL = import.meta.env?.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

async function request(endpoint, options = {}) {
  const url = `${API_BASE_URL}${endpoint}`;
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };

  try {
    const response = await fetch(url, {
      ...options,
      headers,
    });

    if (!response.ok) {
      const errorBody = await response.json().catch(() => ({}));
      const errorMessage =
        errorBody.detail || `Request failed with status ${response.status}: ${response.statusText}`;
      throw new Error(errorMessage);
    }

    return await response.json();
  } catch (error) {
    console.error(`[API Error] ${options.method || 'GET'} ${endpoint}:`, error);
    throw error;
  }
}

export async function getScenarios() {
  return request('/demo/scenarios');
}

export async function runSimulation(data) {
  return request('/simulate', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function getAgents() {
  return request('/agents');
}

export async function resetDemo() {
  return request('/demo/reset', {
    method: 'POST',
  });
}

export async function getDecisions() {
  return request('/decisions');
}

export async function analyzeWithAI(data) {
  return request('/ai-analyze', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export default {
  getScenarios,
  runSimulation,
  getAgents,
  resetDemo,
  getDecisions,
  analyzeWithAI,
};
