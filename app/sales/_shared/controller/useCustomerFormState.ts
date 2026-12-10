"use client";

import { useState } from "react";

export function useCustomerFormState() {
  // ---------------------------------------------------------------------------
  // ESTADO MODAL REGISTRO DE CLIENTE
  // ---------------------------------------------------------------------------
  const [newCustomerModalOpen, setNewCustomerModalOpen] = useState<boolean>(false);
  const [newCustomerType, setNewCustomerType] = useState<"Natural" | "Legal">("Natural");
  const [newCustomerDoc, setNewCustomerDoc] = useState<string>("");
  const [newCustomerName, setNewCustomerName] = useState<string>("");
  const [newCustomerLastName, setNewCustomerLastName] = useState<string>("");
  const [newCustomerPhone, setNewCustomerPhone] = useState<string>("");
  const [savingCustomer, setSavingCustomer] = useState<boolean>(false);
  return {
    newCustomerModalOpen,
    setNewCustomerModalOpen,
    newCustomerType,
    setNewCustomerType,
    newCustomerDoc,
    setNewCustomerDoc,
    newCustomerName,
    setNewCustomerName,
    newCustomerLastName,
    setNewCustomerLastName,
    newCustomerPhone,
    setNewCustomerPhone,
    savingCustomer,
    setSavingCustomer,
  };
}
