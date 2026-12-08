import { apiRequest } from "./authService";

function adminRequest(path, token, method = "GET", body) {
  const options = {
    method,
    headers: { Authorization: `Bearer ${token}` },
  };
  if (body !== undefined) options.body = JSON.stringify(body);
  return apiRequest(path, options);
}

export const fetchAdminDashboard = (token) => adminRequest("/admin/dashboard", token);
export const fetchAdminUsers = (token) => adminRequest("/admin/users", token);
export const fetchRoleOptions = (token) => adminRequest("/admin/role-options", token);
export const createAdminUser = (token, user) => adminRequest("/admin/users", token, "POST", user);
export const updateAdminUser = (token, userId, changes) => adminRequest(`/admin/users/${userId}`, token, "PATCH", changes);
export const deleteAdminUser = (token, userId) => adminRequest(`/admin/users/${userId}`, token, "DELETE");
export const fetchAdminRoles = (token) => adminRequest("/admin/roles", token);
export const createAdminRole = (token, role) => adminRequest("/admin/roles", token, "POST", role);
export const updateAdminRole = (token, roleId, changes) => adminRequest(`/admin/roles/${roleId}`, token, "PATCH", changes);
export const updateAdminRolePermissions = (token, roleId, permisos) => adminRequest(
  `/admin/roles/${roleId}/permissions`,
  token,
  "PUT",
  { permisos },
);
export const deleteAdminRole = (token, roleId) => adminRequest(`/admin/roles/${roleId}`, token, "DELETE");
export const fetchAdminClients = (token) => adminRequest("/admin/clients", token);
export const createAdminClient = (token, client) => adminRequest("/admin/clients", token, "POST", client);
export const updateAdminClient = (token, clientId, changes) => adminRequest(`/admin/clients/${clientId}`, token, "PATCH", changes);
export const deleteAdminClient = (token, clientId) => adminRequest(`/admin/clients/${clientId}`, token, "DELETE");
export const fetchAdminServices = (token) => adminRequest("/admin/services", token);
export const createAdminService = (token, service) => adminRequest("/admin/services", token, "POST", service);
export const updateAdminService = (token, serviceId, changes) => adminRequest(`/admin/services/${serviceId}`, token, "PATCH", changes);
export const deleteAdminService = (token, serviceId) => adminRequest(`/admin/services/${serviceId}`, token, "DELETE");
export const fetchAdminProducts = (token) => adminRequest("/admin/products", token);
export const createAdminProduct = (token, product) => adminRequest("/admin/products", token, "POST", product);
export const updateAdminProduct = (token, productId, changes) => adminRequest(`/admin/products/${productId}`, token, "PATCH", changes);
export const deleteAdminProduct = (token, productId) => adminRequest(`/admin/products/${productId}`, token, "DELETE");

function queryString(filters) {
  const query = new URLSearchParams(
    Object.entries(filters).filter(([, value]) => value !== "" && value !== null && value !== undefined),
  );
  return query.size ? `?${query}` : "";
}

export const fetchAdminOrders = (token, filters) => adminRequest(`/admin/orders${queryString(filters)}`, token);
export const fetchAdminOrder = (token, reference) => adminRequest(`/admin/orders/${encodeURIComponent(reference)}`, token);
export const updateAdminOrderStatus = (token, reference, orderStatus) => adminRequest(
  `/admin/orders/${encodeURIComponent(reference)}`,
  token,
  "PATCH",
  { order_status: orderStatus },
);
export const fetchAdminSalesReport = (token, filters) => adminRequest(`/admin/reports/sales${queryString(filters)}`, token);
