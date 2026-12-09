import {FC, useEffect, useId, useRef, useState} from 'react';
import {useEmployeesList} from '@/hooks/employees/useEmployeesList';
import styles from '@/app/components/forms/OrderForm/orderForm.module.scss';
import {Button, Input} from '@/app/components/ui';
import {Select} from '@/app/components/ui/Select/Select';
import {IEmployee} from '@/types/employee';
import {useFieldArray} from 'react-hook-form';
import {Price} from '@/app/components/ui/Price/Price';
import {WorkAutocomplete} from './WorkAutocomplete';
import {useServiceTemplates} from '@/hooks/serviceTemplates/useServiceTemplates';
import {IServicePackage} from '@/types/serviceTemplate';
import {toNumberOrNull} from '../orderFormSchema';
import clsx from 'clsx';

interface WorksProps {
    register: any;
    setValue?: (name: any, value: any) => void;
    watched: any[];
    control: any;
    appendMaterial?: (material: any) => void;
    errors?: any;
}

export const Works: FC<WorksProps> = ({register, setValue, watched, control, appendMaterial, errors}) => {
    const titleId = useId();
    const {data: employeesData} = useEmployeesList();
    const {data: templates} = useServiceTemplates();
    const employees = employeesData?.data || [];
    const packages: IServicePackage[] = templates?.packages || [];

    const [showPackages, setShowPackages] = useState(false);
    const dropdownRef = useRef<HTMLDivElement>(null);

    const {fields, append, remove} = useFieldArray({control, name: 'works'});

    useEffect(() => {
        const handler = (e: MouseEvent) => {
            if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
                setShowPackages(false);
            }
        };
        document.addEventListener('mousedown', handler);
        return () => document.removeEventListener('mousedown', handler);
    }, []);


    const handleAddWork = () => {
        append({name: '', employeeId: watched[0]?.employeeId || ''});
    };

    const handleApplyPackage = (pkg: IServicePackage) => {
        const defaultEmployeeId = watched[0]?.employeeId || '';

        pkg.works?.forEach((work) => {
            append({
                name: work.name,
                price: work.price ?? '',
                employeeId: defaultEmployeeId,
            });
        });

        pkg.materials?.forEach((mat) => {
            appendMaterial?.({
                name: mat.name,
                count: mat.count ?? 1,
                price: mat.price ?? '',
            });
        });

        setShowPackages(false);
    };

    return (
        <section className={styles.section} aria-labelledby={titleId}>
            <div className={styles.sectionHeader}>
                <h3 id={titleId} className={styles.sectionTitle}>Роботи</h3>

                {packages.length > 0 && (
                    <Select
                        options={packages.map((pkg) => ({
                            ...pkg,
                            value: pkg.name,
                            label: pkg.name,
                        }))}
                        value=""
                        className={styles.packageSelect}
                        placeholder="Додати пакет послуг"
                        ariaLabel="Додати пакет послуг"
                        onChange={(_, pkg) => handleApplyPackage(pkg)}
                    />
                )}
            </div>

            {fields.map((field, index) => (
                <div key={field.id} className={clsx(styles.dynamicRow, styles.works)} role="group" aria-label={`Робота ${index + 1}`}>
                    <div className={styles.rowIndex} aria-hidden="true">{index + 1}</div>

                    <div className={styles.rowName}>
                        <WorkAutocomplete
                            value={watched[index]?.name || ''}
                            onChange={(val, defaultPrice) => {
                                setValue && setValue(`works.${index}.name`, val);
                                if (defaultPrice != null && !watched[index]?.price) {
                                    setValue && setValue(`works.${index}.price`, defaultPrice);
                                }
                            }}
                            placeholder="Назва роботи"
                        />
                    </div>

                    <Select<IEmployee>
                        options={employees.map((e: IEmployee) => ({
                            ...e,
                            value: e.id,
                            label: `${e.name} ${e?.role && `(${e.role})`}`,
                            id: e.id,
                        }))}
                        value={watched[index]?.employeeId || ''}
                        className={styles.rowEmployee}
                        onChange={(id) => {
                            setValue && setValue(`works.${index}.employeeId`, id);
                        }}
                        placeholder="Майстер"
                        ariaLabel={`Майстер, рядок ${index + 1}`}
                        clearable
                        onClear={() => setValue && setValue(`works.${index}.employeeId`, '')}
                    />

                    <Input
                        {...register(`works.${index}.price`, {setValueAs: toNumberOrNull})}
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
                <Button iconType="plus" className={styles.addItem} type="button" onClick={handleAddWork}>
                    Додати роботу
                </Button>

                <div className={styles.subtotal}>
                    <span>Загальна вартість робіт:</span>
                    <strong><Price value={watched?.reduce((sum, item) => sum + Number(item.price || 0), 0)} /></strong>
                </div>
            </div>
        </section>
    );
};
