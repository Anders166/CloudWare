import { useEffect, useMemo, useState } from "react";
import { ApiError, fetchCurrentUser, signIn } from "../services/authService";
import AuthContext from "./authContextInstance";

const TOKEN_KEY = "cloudware_access_token";

function storedToken() {
  return localStorage.getItem(TOKEN_KEY) || sessionStorage.getItem(TOKEN_KEY);
}

function clearStoredToken() {
  localStorage.removeItem(TOKEN_KEY);
  sessionStorage.removeItem(TOKEN_KEY);
}

export function AuthProvider({ children }) {
  const [auth, setAuth] = useState(null);
  const [loading, setLoading] = useState(() => Boolean(storedToken()));
  const [sessionError, setSessionError] = useState("");

  useEffect(() => {
    let active = true;
    const token = storedToken();

    if (!token) {
      return () => {
        active = false;
      };
    }

    fetchCurrentUser(token)
      .then((user) => {
        if (active) setAuth({ token, user });
      })
      .catch((error) => {
        if (!active) return;
        if (error instanceof ApiError && [401, 403].includes(error.status)) {
          clearStoredToken();
        } else {
          setSessionError(error.message);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const value = useMemo(() => ({
    auth,
    loading,
    sessionError,
    async login(credentials, rememberMe) {
      const result = await signIn(credentials);
      clearStoredToken();
      const storage = rememberMe ? localStorage : sessionStorage;
      storage.setItem(TOKEN_KEY, result.access_token);
      setSessionError("");
      setAuth({ token: result.access_token, user: result.user });
      return result.user;
    },
    logout() {
      clearStoredToken();
      setSessionError("");
      setAuth(null);
    },
  }), [auth, loading, sessionError]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
