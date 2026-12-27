import { useEffect, useRef } from "react";

interface GoogleCredentialResponse {
  credential: string;
}

interface GoogleAccountsId {
  initialize: (config: {
    client_id: string;
    callback: (response: GoogleCredentialResponse) => void;
  }) => void;
  renderButton: (
    parent: HTMLElement,
    options: { theme?: string; size?: string; width?: number; text?: string }
  ) => void;
}

declare global {
  interface Window {
    google?: {
      accounts?: {
        id?: GoogleAccountsId;
      };
    };
  }
}

interface Props {
  onCredential: (credential: string) => void;
}

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || "";

export function GoogleSignInButton({ onCredential }: Props) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!GOOGLE_CLIENT_ID || !containerRef.current) return;
    const gsi = window.google?.accounts?.id;
    if (!gsi) return;

    gsi.initialize({
      client_id: GOOGLE_CLIENT_ID,
      callback: (res) => {
        if (res.credential) {
          onCredential(res.credential);
        }
      },
    });
    containerRef.current.innerHTML = "";
    gsi.renderButton(containerRef.current, {
      theme: "filled_black",
      size: "large",
      width: 340,
      text: "continue_with",
    });
  }, [onCredential]);

  if (!GOOGLE_CLIENT_ID) {
    return (
      <div
        className="muted"
        style={{
          marginTop: 12,
          padding: "10px 12px",
          border: "1px dashed var(--border)",
          borderRadius: 10,
          textAlign: "center",
        }}
      >
        Set <code>VITE_GOOGLE_CLIENT_ID</code> in <code>frontend/.env</code> to
        enable Google Sign-In.
      </div>
    );
  }

  return (
    <div style={{ marginTop: 12, display: "flex", justifyContent: "center" }}>
      <div ref={containerRef} />
    </div>
  );
}
