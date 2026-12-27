import { legalContact } from "@/lib/legal-contact";

export function LegalContact() {
  return <a href={`mailto:${legalContact.email}`}>{legalContact.email}</a>;
}
