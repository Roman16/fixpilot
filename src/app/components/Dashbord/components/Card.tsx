import styles from '../dashboard.module.scss'
import {FC, ReactNode} from "react";
import clsx from "clsx";

interface CardProps {
    title: string;
    value: ReactNode;
    /** secondary line under the value, e.g. a comparison with the previous month */
    hint?: ReactNode;
    tone?: 'neutral' | 'up' | 'down';
}

export const Card: FC<CardProps> = ({title, value, hint, tone = 'neutral'}) => (
    <div className={styles.card}>
        <h2 className={styles.cardTitle}>{title}</h2>
        <p className={styles.cardValue}>{value}</p>
        {hint && <p className={clsx(styles.cardHint, tone === 'up' && styles.up, tone === 'down' && styles.down)}>{hint}</p>}
    </div>
)
