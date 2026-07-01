const TOKEN_KEY = 'kws_admin_token';

function storage(): Storage | null {
  if (typeof sessionStorage === 'undefined') return null;
  return sessionStorage;
}

export function getAdminToken(): string | null {
  return storage()?.getItem(TOKEN_KEY) ?? null;
}

export function setAdminToken(token: string): void {
  storage()?.setItem(TOKEN_KEY, token);
}

export function clearAdminToken(): void {
  storage()?.removeItem(TOKEN_KEY);
}

export function isAdminLoggedIn(): boolean {
  return !!getAdminToken();
}

export function loginAdmin(token: string) {
  setAdminToken(token);
}

export function logoutAdmin() {
  clearAdminToken();
}
