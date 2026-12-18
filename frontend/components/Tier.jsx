import { label } from "@/lib/format";

export default function Tier({ tier, status }) {
  return <span className={`tier ${tier || "none"}`}>{tier || label(status) || "unscored"}</span>;
}
