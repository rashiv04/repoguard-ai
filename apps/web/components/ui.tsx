import Link from "next/link";
export function Heading({
  eyebrow,
  title,
  description,
}: {
  eyebrow: string;
  title: string;
  description: string;
}) {
  return (
    <div className="heading">
      <div className="eyebrow">{eyebrow}</div>
      <h1>{title}</h1>
      <p>{description}</p>
    </div>
  );
}
export function ErrorBox({ error }: { error: Error | null }) {
  return error ? (
    <div role="alert" className="error">
      {error.message} <Link href="/login">Sign in</Link>
    </div>
  ) : null;
}
export function Loading() {
  return <div role="status" aria-label="Loading" className="skeleton" />;
}
export function Badge({ value }: { value: string }) {
  return <span className={"badge " + value}>{value}</span>;
}
export function Empty({ text }: { text: string }) {
  return (
    <div className="empty">
      <span className="accent">◇</span>
      <h3>{text}</h3>
      <p>Your workspace will reflect actual repository and scanner data.</p>
    </div>
  );
}
