const LOWERCASE = "abcdefghijkmnopqrstuvwxyz";
const UPPERCASE = "ABCDEFGHJKLMNPQRSTUVWXYZ";
const DIGITS = "23456789";
const SYMBOLS = "!@#$%^&*-_=+?";
const ALL = LOWERCASE + UPPERCASE + DIGITS + SYMBOLS;

export const GENERATED_PASSWORD_LENGTH = 20;

/**
 * Return a random index below ``max`` from the platform's secure random
 * source. Values that would make some indexes more likely are rejected.
 */
function randomIndex(max: number): number {
  const limit = 2 ** 32 - (2 ** 32 % max);
  const buffer = new Uint32Array(1);
  do {
    globalThis.crypto.getRandomValues(buffer);
  } while (buffer[0] >= limit);
  return buffer[0] % max;
}

function pick(characters: string): string {
  return characters.charAt(randomIndex(characters.length));
}

/**
 * Generate a random password with at least one lowercase letter, uppercase
 * letter, digit and symbol. Characters that are easy to confuse, such as 0
 * and O, are left out.
 */
export function generatePassword(
  length: number = GENERATED_PASSWORD_LENGTH,
): string {
  const characters = [
    pick(LOWERCASE),
    pick(UPPERCASE),
    pick(DIGITS),
    pick(SYMBOLS),
  ];
  while (characters.length < length) {
    characters.push(pick(ALL));
  }
  const shuffled: string[] = [];
  while (characters.length > 0) {
    const [next] = characters.splice(randomIndex(characters.length), 1);
    shuffled.push(next);
  }
  return shuffled.join("");
}

export interface PasswordStrength {
  score: 0 | 1 | 2 | 3 | 4;
  label: string;
}

const STRENGTH_LABELS = [
  "Too short",
  "Weak",
  "Fair",
  "Good",
  "Strong",
] as const;

/**
 * Rough strength of a password for the meter beside a field. It looks only at
 * length and the mix of character types, so it guides the user and is not a
 * security check: the server enforces the real rules.
 */
export function passwordStrength(password: string): PasswordStrength {
  if (password.length === 0) {
    return { score: 0, label: "" };
  }
  if (password.length < 8) {
    return { score: 0, label: STRENGTH_LABELS[0] };
  }
  const kinds = [/[a-z]/, /[A-Z]/, /\d/, /[^A-Za-z0-9]/].filter((pattern) =>
    pattern.test(password),
  ).length;
  let score = kinds - 1 + (password.length >= 12 ? 1 : 0);
  if (password.length >= 16) {
    score += 1;
  }
  const clamped = Math.min(Math.max(score, 1), 4) as 1 | 2 | 3 | 4;
  return { score: clamped, label: STRENGTH_LABELS.at(clamped) ?? "Weak" };
}
