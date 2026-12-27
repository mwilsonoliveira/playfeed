import "server-only";

// Public contact and operator confirmed by the project owner on 2026-12-26.
// They are intentionally published; never put private credentials here.
const defaultEmail = "social.mwilson@gmail.com";
const operator = process.env.PLAYFEED_OPERATOR_NAME?.trim() || "Playfeed (projeto independente, sem empresa constituída)";
const email = process.env.PLAYFEED_CONTACT_EMAIL?.trim();

export const legalContact = {
  operator,
  email: email && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ? email : defaultEmail,
};
