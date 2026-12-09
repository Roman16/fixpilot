'use client';

import React, {useEffect, useState} from "react";
import {IClient} from "@/types/client";
import {Option, Select} from "@/app/components/ui/Select/Select";
import {useClientsList} from "@/hooks/clients/useClientsList";
import {debounce} from "@/utils/debounce";
import {IVehicle} from "@/types/vehicles";

interface ClientAutocompleteProps {
    value: string | null;
    onChange: (value: IClient | undefined) => void;
    onSetVehicles?: (vehicles: IVehicle[]) => void;
    disabled: boolean;
    error?: string;
}

export const ClientAutocomplete: React.FC<ClientAutocompleteProps> = ({
                                                                          value,
                                                                          onChange,
                                                                          disabled,
                                                                          onSetVehicles,
                                                                          error
                                                                      }) => {
    const [search, setSearch] = useState("");

    const {data} = useClientsList(1, 50, search);
    const clients = data?.data ?? [];

    const handleChange = debounce((text: string) => setSearch(text));

    const onSelectHandle = (id: string) => {
        const client = clients.find(c => c.id === id);
        onChange(client)
    }

    const options = clients.map((c: IClient) => ({...c, value: c.id, label: c.name + ' ' + c.phone}))

    useEffect(() => {
        if(value) {
            if (onSetVehicles) {
                onSetVehicles(data?.data?.find(c => c.id === value)?.vehicles || [])
            }
        }
    }, [data])

    return (
        <Select<Option<IClient>>
            searchable
            label={'Клієнт'}
            value={value}
            options={options}
            optionRender={(option) => (
              <>
                  {option.name} - {option.phone}
                  <br />
                  {option.vehicles?.[0]?.brand || ''} {option.vehicles?.[0]?.model || ''}
              </>
            )}
            disabled={disabled}
            error={error}

            onChange={onSelectHandle}
            onInputChange={handleChange}
        />
    );
};
