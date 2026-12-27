import { legalContact } from "@/lib/legal-contact";

export function LegalContact() {
  return legalContact.email ? <a href={`mailto:${legalContact.email}`}>{legalContact.email}</a> : <span>canal de atendimento a ser informado antes da publicação definitiva</span>;
}
