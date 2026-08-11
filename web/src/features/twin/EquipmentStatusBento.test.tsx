import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { EquipmentStatusBento } from "./EquipmentStatusBento";

const EQUIPMENT = Array.from({ length: 10 }, (_, index) => ({
  asset_id: index === 0 ? "P-2" : `DEMO-${index + 1}`,
  kind: index % 2 === 0 ? "pump" as const : "sensor" as const,
  status: index === 0 ? "critical" as const : "normal" as const,
  simulated: true,
}));

describe("EquipmentStatusBento", () => {
  it("renders the API-owned total and one bento tile per each of ten devices", () => {
    render(<EquipmentStatusBento equipment={EQUIPMENT} total={10} simulated={true} />);
    expect(screen.getByTestId("equipment-total")).toHaveTextContent("10");
    expect(screen.getAllByTestId("equipment-bento-tile")).toHaveLength(10);
    expect(screen.getByText("Equipment Status Demo")).toBeVisible();
  });

  it("blinks every critical tile but never a normal tile", () => {
    render(<EquipmentStatusBento equipment={EQUIPMENT} total={10} simulated={true} />);
    expect(screen.getByTestId("equipment-P-2")).toHaveClass("critical-blink");
    expect(screen.getByTestId("equipment-DEMO-2")).not.toHaveClass("critical-blink");
    expect(screen.getByTestId("equipment-P-2")).toHaveAccessibleName(/P-2.*วิกฤต/);
  });
});
