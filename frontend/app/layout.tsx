import "./globals.css";
export const metadata = {
  title: "MolGen Intelligence | Research workspace",
  description: "Structure-based molecular research workspace",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
