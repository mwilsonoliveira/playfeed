import "server-only";

// Public business contact details. Never put private credentials here.
const operator = process.env.PLAYFEED_OPERATOR_NAME?.trim() || "Playfeed";
const email = process.env.PLAYFEED_CONTACT_EMAIL?.trim();

export const legalContact = {
  operator,
  email: email && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ? email : null,
};
