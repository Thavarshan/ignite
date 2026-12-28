import { createRef } from "react";
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  Table,
  TableBody,
  TableCaption,
  TableCell,
  TableFooter,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

function People() {
  return (
    <Table>
      <TableCaption>Team members</TableCaption>
      <TableHeader>
        <TableRow>
          <TableHead>Name</TableHead>
          <TableHead>Role</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        <TableRow data-state="selected">
          <TableCell>Ada</TableCell>
          <TableCell>Engineer</TableCell>
        </TableRow>
        <TableRow>
          <TableCell>Grace</TableCell>
          <TableCell>Admiral</TableCell>
        </TableRow>
      </TableBody>
      <TableFooter>
        <TableRow>
          <TableCell>Total</TableCell>
          <TableCell>2</TableCell>
        </TableRow>
      </TableFooter>
    </Table>
  );
}

describe("Table", () => {
  it("renders a scrollable container around the table", () => {
    const { container } = render(<People />);

    const wrapper = container.querySelector('[data-slot="table-container"]');
    expect(wrapper).toHaveClass(
      "overflow-x-auto",
      "w-full",
      "rounded-xl",
      "bg-card",
      "shadow-sm",
      "ring-1",
      "ring-foreground/10",
    );
    expect(within(wrapper as HTMLElement).getByRole("table")).toHaveAttribute(
      "data-slot",
      "table",
    );
  });

  it("renders a semantic table with headers, body rows and footer", () => {
    const { container } = render(<People />);

    const table = screen.getByRole("table");
    expect(within(table).getAllByRole("columnheader")).toHaveLength(2);
    expect(
      within(table).getByRole("columnheader", { name: "Name" }),
    ).toHaveClass("text-left");
    expect(
      container.querySelector('[data-slot="table-header"]'),
    ).not.toHaveClass("bg-muted/30");
    expect(container.querySelector('[data-slot="table-row"]')).toHaveClass(
      "border-border/70",
    );
    expect(within(table).getAllByRole("row")).toHaveLength(4);
    expect(within(table).getByText("Ada").tagName).toBe("TD");
  });

  it("renders the caption and marks each part with its slot", () => {
    const { container } = render(<People />);

    expect(screen.getByText("Team members")).toHaveAttribute(
      "data-slot",
      "table-caption",
    );
    expect(container.querySelector('[data-slot="table-header"]')?.tagName).toBe(
      "THEAD",
    );
    expect(container.querySelector('[data-slot="table-body"]')?.tagName).toBe(
      "TBODY",
    );
    expect(container.querySelector('[data-slot="table-footer"]')?.tagName).toBe(
      "TFOOT",
    );
    expect(screen.getByText("Ada").closest("tr")).toHaveAttribute(
      "data-slot",
      "table-row",
    );
    expect(screen.getByText("Ada")).toHaveAttribute("data-slot", "table-cell");
  });

  it("exposes the selected state of a row through data-state", () => {
    render(<People />);

    expect(screen.getByText("Ada").closest("tr")).toHaveAttribute(
      "data-state",
      "selected",
    );
  });

  it("merges custom class names on every part", () => {
    render(
      <Table className="table-x">
        <TableCaption className="caption-x">Cap</TableCaption>
        <TableHeader className="thead-x">
          <TableRow className="row-x">
            <TableHead className="head-x">H</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody className="tbody-x">
          <TableRow>
            <TableCell className="cell-x">C</TableCell>
          </TableRow>
        </TableBody>
        <TableFooter className="tfoot-x">
          <TableRow>
            <TableCell>F</TableCell>
          </TableRow>
        </TableFooter>
      </Table>,
    );

    expect(screen.getByRole("table")).toHaveClass("table-x", "w-full");
    expect(screen.getByText("Cap")).toHaveClass("caption-x");
    expect(screen.getByText("H").closest("thead")).toHaveClass("thead-x");
    expect(screen.getByText("C").closest("tbody")).toHaveClass("tbody-x");
    expect(screen.getByText("H").closest("tr")).toHaveClass("row-x");
    expect(screen.getByText("H")).toHaveClass("head-x");
    expect(screen.getByText("C")).toHaveClass("cell-x");
    expect(screen.getByText("F").closest("tfoot")).toHaveClass("tfoot-x");
  });

  it("forwards refs to each table element", () => {
    const tableRef = createRef<HTMLTableElement>();
    const headerRef = createRef<HTMLTableSectionElement>();
    const bodyRef = createRef<HTMLTableSectionElement>();
    const footerRef = createRef<HTMLTableSectionElement>();
    const rowRef = createRef<HTMLTableRowElement>();
    const headRef = createRef<HTMLTableCellElement>();
    const cellRef = createRef<HTMLTableCellElement>();
    const captionRef = createRef<HTMLTableCaptionElement>();

    render(
      <Table ref={tableRef}>
        <TableCaption ref={captionRef}>Cap</TableCaption>
        <TableHeader ref={headerRef}>
          <TableRow ref={rowRef}>
            <TableHead ref={headRef}>H</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody ref={bodyRef}>
          <TableRow>
            <TableCell ref={cellRef}>C</TableCell>
          </TableRow>
        </TableBody>
        <TableFooter ref={footerRef}>
          <TableRow>
            <TableCell>F</TableCell>
          </TableRow>
        </TableFooter>
      </Table>,
    );

    expect(tableRef.current).toBe(screen.getByRole("table"));
    expect(captionRef.current).toHaveTextContent("Cap");
    expect(headerRef.current?.tagName).toBe("THEAD");
    expect(rowRef.current?.tagName).toBe("TR");
    expect(headRef.current).toBe(screen.getByRole("columnheader"));
    expect(bodyRef.current?.tagName).toBe("TBODY");
    expect(cellRef.current).toBe(screen.getByRole("cell", { name: "C" }));
    expect(footerRef.current?.tagName).toBe("TFOOT");
  });
});
