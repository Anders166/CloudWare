import { apiRequest } from "./authService";

export function createPaymentCheckout(checkout, token) {
  const headers = token ? { Authorization: `Bearer ${token}` } : {};
  return apiRequest("/payments/checkout", {
    method: "POST",
    headers,
    body: JSON.stringify(checkout),
  });
}

export function fetchCustomerOrders(token, offset = 0, limit = 20) {
  const query = new URLSearchParams({ offset: String(offset), limit: String(limit) });
  return apiRequest(`/payments/my-orders?${query}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
}

export function fetchPaymentStatus(reference, options = {}) {
  const params = {};
  if (typeof options === "string") params.transaction_id = options;
  else Object.entries(options).forEach(([key, value]) => {
    if (value) params[key] = value;
  });
  const query = Object.keys(params).length
    ? `?${new URLSearchParams(params)}`
    : "";
  return apiRequest(`/payments/${encodeURIComponent(reference)}${query}`);
}

export function simulatePayment(reference, statusResult) {
  const query = new URLSearchParams({ status_result: statusResult });
  return apiRequest(`/payments/simulator/${encodeURIComponent(reference)}?${query}`, {
    method: "POST",
  });
}
