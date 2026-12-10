import { Link } from "react-router-dom";
import { Compass } from "lucide-react";
import { EmptyState } from "../components/ui";

export default function NotFound() {
  return (
    <div className="glass">
      <EmptyState icon={Compass} title="Page not found" message="The page you are looking for doesn't exist."
        action={<Link to="/dashboard" className="btn-primary">Go to dashboard</Link>} />
    </div>
  );
}
