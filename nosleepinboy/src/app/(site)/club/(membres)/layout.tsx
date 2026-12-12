import { requireViewer } from "@/lib/club";
import { ClubNav } from "@/components/ClubClient";

export const dynamic = "force-dynamic";

/** Pages réservées aux membres abonnés (et à toi en admin). */
export default async function MembersLayout({ children }: { children: React.ReactNode }) {
  await requireViewer();
  return (
    <>
      <ClubNav />
      <div className="halo min-h-[70vh]">
        <div className="mx-auto max-w-4xl px-4 py-8">{children}</div>
      </div>
    </>
  );
}
