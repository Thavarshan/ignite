import Head from "@/lib/head";
import Link from "@/lib/link";
import { Button } from "@/components/ui/button";

/**
 * Shown for URLs that do not match a page. Links back to the home page.
 */
export default function NotFoundPage() {
  return (
    <>
      <Head>
        <title>Page not found · Ignite</title>
      </Head>
      <main className="flex min-h-screen flex-col items-center justify-center gap-4 bg-muted/30 px-4 text-center">
        <p className="text-sm font-medium text-muted-foreground">404</p>
        <h1 className="text-3xl font-semibold tracking-tight">
          Page not found
        </h1>
        <p className="max-w-md text-sm text-muted-foreground">
          The page you are looking for does not exist or has moved.
        </p>
        <Button asChild>
          <Link href="/">Back to home</Link>
        </Button>
      </main>
    </>
  );
}
