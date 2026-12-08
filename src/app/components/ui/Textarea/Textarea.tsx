import React, {TextareaHTMLAttributes, useId} from 'react';
import styles from '../Input/input.module.scss';
import clsx from 'clsx';

export interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
    label?: string;
    error?: string;
}

export const Textarea: React.FC<TextareaProps> = ({
                                                      value,
                                                      onChange,
                                                      placeholder,
                                                      label,
                                                      error,
                                                      id,
                                                      className,
                                                      ...rest
                                                  }) => {
    const generatedId = useId();
    const inputId = id || generatedId;
    const errorId = `${inputId}-error`;
    const describedBy = [rest['aria-describedby'], error ? errorId : undefined].filter(Boolean).join(' ') || undefined;

    return (
        <div className={clsx(styles.inputWrapper, className, {[styles.error]: !!error})}>
            {label && <label htmlFor={inputId} className={styles.label}>{label}</label>}

            <textarea
                className={clsx(styles.input, styles.textarea)}
                value={value}
                onChange={onChange}
                placeholder={placeholder}
                id={inputId}
                {...rest}
                aria-invalid={error ? true : rest['aria-invalid']}
                aria-describedby={describedBy}
            />

            {error && <span id={errorId} className={styles.errorText}>{error}</span>}
        </div>
    );
};
