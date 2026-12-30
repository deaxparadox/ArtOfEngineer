import './globals.css';

export const metadata = {
  title: 'Freight queue | Acme',
  description: 'Inspect the status of synthetic freight jobs.',
};

export default function RootLayout({ children }) {
  return <html lang="en"><body>{children}</body></html>;
}
