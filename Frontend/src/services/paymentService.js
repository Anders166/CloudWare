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

export function fetchPaymentStatus(reference, transactionId) {
  const query = transactionId
    ? `?${new URLSearchParams({ transaction_id: transactionId })}`
    : "";
  return apiRequest(`/payments/${encodeURIComponent(reference)}${query}`);
}
