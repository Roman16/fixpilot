import React from 'react';
import clsx from 'clsx';
import styles from './skeleton.module.scss';

interface SkeletonProps {
    width?: string | number;
    height?: string | number;
    circle?: boolean;
    className?: string;
}

export const Skeleton: React.FC<SkeletonProps> = ({width, height, circle, className}) => (
    <span
        aria-hidden="true"
        className={clsx(styles.skeleton, circle && styles.circle, className)}
        style={{width, height}}
    />
);
