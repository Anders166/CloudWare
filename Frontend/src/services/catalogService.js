import { apiRequest } from "./authService";

export const fetchProducts = () => apiRequest("/catalog/products");
export const fetchProduct = (productId) => apiRequest(`/catalog/products/${productId}`);
export const fetchServices = () => apiRequest("/catalog/services");
export const fetchService = (serviceId) => apiRequest(`/catalog/services/${serviceId}`);
