import React from 'react';
import clsx from 'clsx';
import styles from './emptyState.module.scss';

interface EmptyStateProps {
    icon?: React.ReactNode;
    title: string;
    text?: string;
    action?: React.ReactNode;
    className?: string;
}

export const EmptyState: React.FC<EmptyStateProps> = ({icon, title, text, action, className}) => (
    <div className={clsx(styles.emptyState, className)}>
        {icon && <div className={styles.icon} aria-hidden="true">{icon}</div>}
        <h2 className={styles.title}>{title}</h2>
        {text && <p className={styles.text}>{text}</p>}
        {action && <div className={styles.action}>{action}</div>}
    </div>
);
