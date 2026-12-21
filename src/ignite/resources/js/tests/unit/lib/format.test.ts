import { afterEach, describe, expect, it, vi } from "vitest";
import {
  firstName,
  formatDateTime,
  formatRelative,
  greeting,
  initialsOf,
  isEdited,
  readingMinutes,
} from "@/lib/format";

const NOW = new Date("2026-01-10T12:00:00.000Z");

function secondsFromNow(seconds: number): string {
  return new Date(NOW.getTime() + seconds * 1000).toISOString();
}

afterEach(() => {
  vi.useRealTimers();
});

describe("formatDateTime", () => {
  it("formats a valid ISO date with a medium date and short time", () => {
    const value = "2026-01-02T03:04:05.000Z";

    expect(formatDateTime(value)).toBe(
      new Intl.DateTimeFormat(undefined, {
        dateStyle: "medium",
        timeStyle: "short",
      }).format(new Date(value)),
    );
  });

  it("returns the input unchanged when it is not a date", () => {
    expect(formatDateTime("not a date")).toBe("not a date");
  });
});

describe("formatRelative", () => {
  it("describes a past time in the largest whole unit", () => {
    expect(formatRelative(secondsFromNow(-3 * 3600), NOW)).toBe("3 hours ago");
    expect(formatRelative(secondsFromNow(-86400), NOW)).toBe("yesterday");
  });

  it("describes a future time", () => {
    expect(formatRelative(secondsFromNow(86400), NOW)).toBe("tomorrow");
    expect(formatRelative(secondsFromNow(2 * 86400), NOW)).toBe("in 2 days");
  });

  it("uses weeks, months, and years for longer gaps", () => {
    expect(formatRelative(secondsFromNow(-2 * 604800), NOW)).toBe(
      "2 weeks ago",
    );
    expect(formatRelative(secondsFromNow(-2 * 2592000), NOW)).toBe(
      "2 months ago",
    );
    expect(formatRelative(secondsFromNow(-2 * 31536000), NOW)).toBe(
      "2 years ago",
    );
  });

  it("uses minutes and seconds for short gaps", () => {
    expect(formatRelative(secondsFromNow(-5 * 60), NOW)).toBe("5 minutes ago");
    expect(formatRelative(secondsFromNow(-45), NOW)).toBe("45 seconds ago");
    expect(formatRelative(secondsFromNow(30), NOW)).toBe("in 30 seconds");
  });

  it("says now for the same instant", () => {
    expect(formatRelative(NOW.toISOString(), NOW)).toBe("now");
  });

  it("returns the input unchanged when it is not a date", () => {
    expect(formatRelative("whenever", NOW)).toBe("whenever");
  });

  it("measures from the current time when no now is given", () => {
    vi.useFakeTimers();
    vi.setSystemTime(NOW);

    expect(formatRelative(secondsFromNow(-7200))).toBe("2 hours ago");
  });
});

describe("greeting", () => {
  function at(hour: number): Date {
    return new Date(2026, 0, 10, hour, 30);
  }

  it("greets in the morning before noon", () => {
    expect(greeting(at(0))).toBe("Good morning");
    expect(greeting(at(11))).toBe("Good morning");
  });

  it("greets in the afternoon from noon until 18:00", () => {
    expect(greeting(at(12))).toBe("Good afternoon");
    expect(greeting(at(17))).toBe("Good afternoon");
  });

  it("greets in the evening from 18:00", () => {
    expect(greeting(at(18))).toBe("Good evening");
    expect(greeting(at(23))).toBe("Good evening");
  });

  it("uses the current time when no date is given", () => {
    vi.useFakeTimers();
    vi.setSystemTime(at(9));

    expect(greeting()).toBe("Good morning");
  });
});

describe("firstName", () => {
  it("returns the first word of a name", () => {
    expect(firstName("Ada Lovelace")).toBe("Ada");
  });

  it("ignores surrounding and repeated whitespace", () => {
    expect(firstName("  Grace   Brewster Hopper ")).toBe("Grace");
  });

  it("returns a single word unchanged", () => {
    expect(firstName("Cher")).toBe("Cher");
  });
});

describe("initialsOf", () => {
  it("uses the first and last words of a full name", () => {
    expect(initialsOf("Ada Lovelace")).toBe("AL");
    expect(initialsOf("Grace Brewster Hopper")).toBe("GH");
  });

  it("uses the first letter of a single word", () => {
    expect(initialsOf("cher")).toBe("C");
  });

  it("uppercases the letters and ignores extra whitespace", () => {
    expect(initialsOf("  ada   lovelace  ")).toBe("AL");
  });

  it("returns an empty string for a blank name", () => {
    expect(initialsOf("   ")).toBe("");
  });
});

describe("isEdited", () => {
  it("ignores changes made within a minute of creation", () => {
    expect(isEdited("2026-01-01T00:00:00Z", "2026-01-01T00:00:30Z")).toBe(
      false,
    );
  });

  it("flags later changes", () => {
    expect(isEdited("2026-01-01T00:00:00Z", "2026-01-01T00:05:00Z")).toBe(true);
  });

  it("is false for invalid dates", () => {
    expect(isEdited("nope", "2026-01-01T00:05:00Z")).toBe(false);
  });
});

describe("readingMinutes", () => {
  it("is at least one minute", () => {
    expect(readingMinutes("")).toBe(1);
    expect(readingMinutes("a few words")).toBe(1);
  });

  it("rounds words at 200 a minute", () => {
    expect(readingMinutes("word ".repeat(450))).toBe(2);
    expect(readingMinutes("word ".repeat(1000))).toBe(5);
  });
});
