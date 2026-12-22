import { useEffect, useLayoutEffect, useState } from "react";
import type { ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { ClerkProvider, useAuth } from "@clerk/react";
import { apiGet } from "@/lib/api";
import { beginSession, configureAuthSession } from "@/lib/session";

interface ClerkConfig {
  enabled: boolean;
  publishable_key: string;
  proxy_url: string;
}

// Brand Clerk once: sign-in, sign-up and the user menu all inherit this.
const appearance = {
  variables: {
    colorPrimary: "#2563EB",
    colorPrimaryForeground: "#FFFFFF",
    colorBackground: "#FFFFFF",
    colorForeground: "#0F172A",
    colorInput: "#FFFFFF",
    colorInputForeground: "#0F172A",
    colorBorder: "#E2E8F0",
    borderRadius: "0.75rem",
    fontFamily: "'DM Sans Variable', ui-sans-serif, sans-serif",
  },
};

// Registers the Clerk session with the fetch layer: every api* call sends the
// bearer token, endSession() hands navigation back to Clerk, and a switched
// session wipes the react-query cache before the next account's data mounts.
function AuthBridge({ children }: { children: ReactNode }) {
  const { isLoaded, sessionId, getToken, signOut } = useAuth();
  const [readySession, setReadySession] = useState<typeof sessionId>(undefined);

  useLayoutEffect(() => {
    if (!isLoaded) return;
    configureAuthSession({
      getToken,
      signOut: async (redirectUrl: string) => {
        await signOut({ redirectUrl });
      },
    });
    if (readySession === sessionId) return;
    if (readySession !== undefined) beginSession();
    setReadySession(sessionId);
  }, [isLoaded, sessionId, readySession, getToken, signOut]);

  return <>{children}</>;
}

// Starts Clerk from the backend's runtime config, so deployed keys need no rebuild.
// Must render inside <BrowserRouter> (main.tsx) so Clerk navigates without reloading.
export default function ClerkAuthProvider({ children }: { children: ReactNode }) {
  const navigate = useNavigate();
  const [config, setConfig] = useState<ClerkConfig | null>(null);
  const [unavailable, setUnavailable] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const load = async (attempt = 0): Promise<void> => {
      try {
        const cfg = await apiGet<ClerkConfig>("/clerk/config");
        if (cfg.enabled) {
          if (!cancelled) setConfig(cfg);
          return;
        }
      } catch {
        // backend restarting — retry below
      }
      if (cancelled) return;
      if (attempt >= 20) {
        setUnavailable(true);
        return;
      }
      setTimeout(() => {
        void load(attempt + 1);
      }, 1500);
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  if (unavailable) {
    return (
      <p className="p-6 text-sm text-slate-500" data-testid="clerk-unavailable">
        Sign-in is unavailable right now. Refresh the page to try again.
      </p>
    );
  }
  if (!config) return null;

  return (
    <ClerkProvider
      publishableKey={config.publishable_key}
      proxyUrl={config.proxy_url || undefined}
      appearance={appearance}
      routerPush={(to: string) => navigate(to)}
      routerReplace={(to: string) => navigate(to, { replace: true })}
      signInUrl="/sign-in"
      signUpUrl="/sign-up"
      signInFallbackRedirectUrl="/"
      signUpFallbackRedirectUrl="/"
      afterSignOutUrl="/"
    >
      <AuthBridge>{children}</AuthBridge>
    </ClerkProvider>
  );
}
