import "./globals.css";
import Providers from "@/components/providers";
export const metadata = {
  title: "RepoGuard AI — Repository security",
  description: "Evidence first. Every repository. Real security auditing.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
