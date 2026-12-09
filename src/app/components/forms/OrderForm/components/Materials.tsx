import React, {useId} from 'react';
import styles from '@/app/components/forms/OrderForm/orderForm.module.scss';
import {Button, Input} from '@/app/components/ui';
import {Price} from '@/app/components/ui/Price/Price';
import {MaterialAutocomplete} from './MaterialAutocomplete';
import {toNumberOrNull} from '../orderFormSchema';
import clsx from 'clsx';

interface MaterialsProps {
    register: any;
    watched: any[];
    control: any;
    setValue: (name: any, value: any) => void;
    fields: any[];
    append: (data: any) => void;
    remove: (index: number) => void;
    errors?: any;
}

export const Materials: React.FC<MaterialsProps> = ({register, watched, fields, append, remove, setValue, errors}) => {
    const titleId = useId();

    return (
        <section className={styles.section} aria-labelledby={titleId}>
            <div className={styles.sectionHeader}>
                <h3 id={titleId} className={styles.sectionTitle}>Матеріали</h3>
            </div>

            {fields.map((field, index) => (
                <div key={field.id} className={clsx(styles.dynamicRow, styles.materials)} role="group" aria-label={`Матеріал ${index + 1}`}>
                    <div className={styles.rowIndex} aria-hidden="true">{index + 1}</div>

                    <div className={styles.rowName}>
                        <MaterialAutocomplete
                            value={watched[index]?.name || ''}
                            onChange={(val, defaultPrice) => {
                                setValue(`materials.${index}.name`, val);
                                if (defaultPrice != null && !watched[index]?.price) {
                                    setValue(`materials.${index}.price`, defaultPrice);
                                }
                            }}
                            placeholder="Назва матеріалу"
                        />
                    </div>

                    <Input
                        {...register(`materials.${index}.count`, {setValueAs: toNumberOrNull})}
                        placeholder="Кількість"
                        aria-label={`Кількість, рядок ${index + 1}`}
                        type="number"
                        inputMode="decimal"
                        error={errors?.[index]?.count?.message}
                        className={styles.rowCount}
                    />

                    <Input
                        {...register(`materials.${index}.price`, {setValueAs: toNumberOrNull})}
                        className={clsx(styles.rowPrice, styles.price)}
                        placeholder="Ціна"
                        aria-label={`Ціна, рядок ${index + 1}`}
                        type="number"
                        inputMode="decimal"
                        error={errors?.[index]?.price?.message}
                        suffix="₴"
                    />

                    <Button
                        className={styles.delete}
                        variant="ghost"
                        iconType="delete"
                        aria-label={`Видалити рядок ${index + 1}`}
                        type="button"
                        onClick={() => remove(index)}
                    />
                </div>
            ))}

            <div className={styles.totalRow}>
                <Button
                    iconType="plus"
                    className={styles.addItem}
                    type="button"
                    onClick={() => append({name: '', count: 1})}
                >
                    Додати матеріал
                </Button>

                <div className={styles.subtotal}>
                    <span>Загальна вартість матеріалів:</span>
                    <strong>
                        <Price
                            value={watched?.reduce(
                                (sum, item) => sum + Number(item.price || 0) * Number(item?.count ?? 0),
                                0
                            )}
                        />
                    </strong>
                </div>
            </div>
        </section>
    );
};
