import React from "react";
import { test, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { Badge, Empty } from "./ui";
test("failed scan is labeled failed", () => {
  render(<Badge value="failed" />);
  expect(screen.getByText("failed")).toBeTruthy();
});
test("empty state makes no clean-security claim", () => {
  render(<Empty text="No findings recorded" />);
  expect(screen.getByText(/actual repository and scanner data/)).toBeTruthy();
});
