import { apiRequest } from "./authService";

export function askChatbot(question, token) {
  return apiRequest("/chatbot", {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    body: JSON.stringify({ question }),
  });
}

export function fetchChatbotFaq() {
  return apiRequest("/chatbot/faq");
}
