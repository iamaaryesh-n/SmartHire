export default function Logo({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden="true">
      <rect width="32" height="32" rx="6" fill="#17262b" />
      <rect x="7" y="8" width="18" height="5" rx="1" fill="#2d3ce0" />
      <rect x="7" y="15" width="12" height="5" rx="1" fill="#f2f4f1" />
      <rect x="7" y="22" width="7" height="3" rx="1" fill="#f2f4f1" />
    </svg>
  );
}
