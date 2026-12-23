// @vitest-environment jsdom
import React from "react";
import { test, expect } from "vitest";
import { render, fireEvent, screen } from "@testing-library/react";
import { Table, fmt } from "./common";
test("formats money and missing values", () => {
  expect(fmt(1234.25, "revenue")).toBe("$1,234.25");
  expect(fmt(null)).toBe("—");
});
test("sorts, searches and handles empty results", async () => {
  render(<Table data={[{ name: "Zulu" }, { name: "Alpha" }]} />);
  fireEvent.click(screen.getByText("Name"));
  expect(document.querySelector("td")?.textContent).toBe("Alpha");
  fireEvent.change(screen.getByPlaceholderText("Search results…"), {
    target: { value: "nothing" },
  });
  expect(await screen.findByText(/No matching rows/)).toBeTruthy();
});
