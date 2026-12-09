"use client"

import styles from "@/app/components/layout/Sidebar/sidebar.module.scss";
import Link from "next/link";
import {JSX} from "react";
import {usePathname} from "next/navigation";
import clsx from "clsx";

interface NavLinkProps {
    href: string;
    label: string;
    /** shorter text for the narrow mobile bottom nav; `label` stays the accessible name */
    shortLabel?: string;
    icon: JSX.Element;
    /** side = desktop sidebar item, bottom = mobile bottom-nav item */
    variant?: 'side' | 'bottom';
}

export const NavLink = ({href, icon, label, shortLabel, variant = 'side'}: NavLinkProps) => {
    const pathname = usePathname();

    const isActive =
        href === "/"
            ? pathname === "/"
            : pathname.startsWith(href);

    return (
        <Link
            href={href}
            aria-current={isActive ? "page" : undefined}
            // the text is hidden when the desktop sidebar is collapsed, so the name and tooltip are explicit
            aria-label={variant === 'side' || shortLabel ? label : undefined}
            title={variant === 'side' ? label : undefined}
            className={clsx(variant === 'bottom' ? styles.bottomLink : styles.link, {[styles.active]: isActive})}
        >
            <span className={styles.icon} aria-hidden="true">{icon}</span>
            <span className={styles.text}>{variant === 'bottom' && shortLabel ? shortLabel : label}</span>
        </Link>
    );
};
