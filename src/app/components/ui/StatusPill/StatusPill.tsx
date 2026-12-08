import React from 'react';
import clsx from 'clsx';
import styles from './statusPill.module.scss';

export type StatusPillVariant = 'info' | 'success' | 'neutral' | 'warning' | 'danger';

interface StatusPillBaseProps {
    variant?: StatusPillVariant;
    children: React.ReactNode;
    className?: string;
}

type StatusPillProps = StatusPillBaseProps &
    (
        | ({ onClick?: undefined } & Omit<React.HTMLAttributes<HTMLSpanElement>, 'onClick' | 'children' | 'className'>)
        | ({ onClick: React.MouseEventHandler<HTMLButtonElement> } & Omit<React.ButtonHTMLAttributes<HTMLButtonElement>, 'children' | 'className' | 'onClick'>)
    );

/** Non-interactive span by default; a real <button> when `onClick` is passed. */
export const StatusPill = ({variant = 'neutral', children, className, onClick, ...rest}: StatusPillProps) => {
    const classes = clsx(styles.pill, styles[variant], onClick && styles.interactive, className);

    const content = (
        <>
            <span className={styles.dot} aria-hidden="true"/>
            {children}
        </>
    );

    if (onClick) {
        return (
            <button
                type="button"
                className={classes}
                onClick={onClick}
                {...(rest as React.ButtonHTMLAttributes<HTMLButtonElement>)}
            >
                {content}
            </button>
        );
    }

    return (
        <span className={classes} {...(rest as React.HTMLAttributes<HTMLSpanElement>)}>
            {content}
        </span>
    );
};
