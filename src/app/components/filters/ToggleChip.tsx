import {ReactNode} from 'react';
import clsx from 'clsx';
import styles from './toggleChip.module.scss';

interface ToggleChipProps {
    pressed: boolean;
    onClick: () => void;
    children: ReactNode;
    className?: string;
}

export const ToggleChip = ({pressed, onClick, children, className}: ToggleChipProps) => (
    <button
        type="button"
        aria-pressed={pressed}
        className={clsx(styles.chip, {[styles.pressed]: pressed}, className)}
        onClick={onClick}
    >
        {children}
    </button>
);
