import Workspace from "../../components/workspace";
export default async function Page({
  params,
}: {
  params: Promise<{ view?: string[] }>;
}) {
  return <Workspace page={(await params).view?.[0] || "overview"} />;
}
