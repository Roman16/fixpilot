import React from 'react';
import clsx from 'clsx';
import styles from './formError.module.scss';

interface FormErrorProps {
    children?: React.ReactNode;
    id?: string;
    className?: string;
}

export const FormError: React.FC<FormErrorProps> = ({children, id, className}) => {
    if (!children) return null;

    return (
        <div id={id} role="alert" className={clsx(styles.formError, className)}>
            {children}
        </div>
    );
};
