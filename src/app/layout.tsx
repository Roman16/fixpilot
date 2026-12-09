import '../styles/global.scss';
import {Providers} from './providers'
import {Toaster} from "react-hot-toast";
import type {Viewport} from "next";
import { Analytics } from '@vercel/analytics/next';
import {Inter} from "next/font/google";

const inter = Inter({
    subsets: ['latin', 'cyrillic'],
    display: 'swap',
});

export const viewport: Viewport = {
    width: "device-width",
    initialScale: 1,
};

export default function RootLayout({children}: Readonly<{ children: React.ReactNode }>) {
    return (
        <html lang="uk" className={inter.className}>
        <body>
        <Providers>
            {children}

            <Analytics />

            <Toaster
                position="top-right"
                reverseOrder={false}
                containerStyle={{zIndex: 'var(--z-toast)'}}
                toastOptions={{
                    style: {
                        background: 'var(--color-surface-2)',
                        color: 'var(--color-text-primary)',
                        border: '1px solid var(--color-border)',
                        borderRadius: 'var(--radius-md)',
                        boxShadow: 'var(--shadow-2)',
                        padding: 'var(--space-3) var(--space-4)',
                    },
                    success: {
                        iconTheme: {
                            primary: 'var(--color-success)',
                            secondary: 'var(--color-surface-2)',
                        },
                    },
                    error: {
                        iconTheme: {
                            primary: 'var(--color-danger)',
                            secondary: 'var(--color-surface-2)',
                        },
                    },
                }}
            />
        </Providers>
        </body>
        </html>
    );
}
