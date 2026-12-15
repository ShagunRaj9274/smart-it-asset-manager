import { Compass } from "lucide-react";
import { LinkButton } from "../components/ui/Button";
import { EmptyState } from "../components/ui/States";

export default function NotFound() {
  return (
    <div className="card mt-10">
      <EmptyState
        icon={<Compass className="h-6 w-6" />}
        title="Page not found"
        message="The page you're looking for doesn't exist or has moved."
        action={<LinkButton to="/">Back to dashboard</LinkButton>}
      />
    </div>
  );
}
