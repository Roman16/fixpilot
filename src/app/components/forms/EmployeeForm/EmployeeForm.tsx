"use client"

import {Button, Input} from "@/app/components/ui";
import styles from "./employeeForm.module.scss";
import {useForm} from 'react-hook-form';
import React from "react";
import {IEmployee, IEmployeeFormValues} from "@/types/employee";

interface EmployeeFormProps {
    onSubmit: (data: any) => void;
    onClose: () => void;
    employee: Partial<IEmployee>;
    loading: boolean;
    /** server error (a `FormError`) rendered above the footer actions; the modal stays open */
    errorSlot?: React.ReactNode;
}

export const EmployeeForm: React.FC<EmployeeFormProps> = ({
                                                              onSubmit,
                                                              onClose,
                                                              employee,
                                                              loading,
                                                              errorSlot
                                                          }) => {
    const {register, handleSubmit} = useForm<IEmployeeFormValues>({
        defaultValues: {
            name: employee?.name || '',
            phone: employee?.phone || '',
            role: employee?.role || '',
            commissionRate: employee?.commissionRate || 40
        }
    });

    return (<form className={styles.form} onSubmit={handleSubmit(onSubmit)}>
        <div className={styles.content}>
        <Input
            placeholder={'Ведіть ім`я працівника'}
            label={'Ім`я'}
            {...register('name')}
        />

        <Input
            placeholder={'Ведіть номер телефон'}
            label={'Телефон'}
            {...register('phone')}
        />

        <Input
            placeholder={'Ведіть посаду працівника'}
            label={'Посада'}
            {...register('role')}
        />

        <Input
            placeholder={'Ведіть відсоток комісії (%)'}
            label={'Відсоток комісії (%)'}
            type="number"
            inputMode="decimal"
            aria-describedby={'commission-description'}
            {...register('commissionRate', {
                valueAsNumber: true
            })}
        />
        <p id={'commission-description'} className={styles.commissionDescriptions}>
            Відсоток від вартості виконаних робіт, який отримує працівник.
        </p>
        </div>

        <div className={styles.footer}>
            {errorSlot}

            <div className={styles.actions}>
                <Button
                    type={'button'}
                    onClick={onClose}
                    disabled={loading}
                >
                    Скасувати
                </Button>

                <Button
                    type="submit"
                    variant={'primary'}
                    isLoading={loading}
                >
                    Зберегти
                </Button>
            </div>
        </div>
    </form>)
}