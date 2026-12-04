/** pdfkit ships no TypeScript declarations; minimal surface used by report/pdf.ts. */
declare module "pdfkit" {
  export function registerStdFonts(...fontData: unknown[]): void;
  const PDFDocument: unknown;
  export default PDFDocument;
}

declare module "pdfkit/standard-fonts/*" {
  const fontData: unknown;
  export default fontData;
}
