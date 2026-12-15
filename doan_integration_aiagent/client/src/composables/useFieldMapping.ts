import { shallowRef, type ShallowRef } from 'vue';
import apiClient from '@/services/api';
import type {
  ExtractedPath,
  FieldDefinition,
  FieldMapping,
  FieldType,
  FieldTypeOption,
} from '@/types/productSync';

interface UseFieldMappingReturn {
  // State
  fieldMappings: ShallowRef<FieldMapping[]>;
  existingFields: ShallowRef<FieldDefinition[]>;
  expandedPaths: ShallowRef<Record<string, boolean>>;
  expandedConfigs: ShallowRef<Record<string, boolean>>;
  // Constants
  fieldTypeOptions: FieldTypeOption[];
  // Actions
  loadFieldDefinitions: () => Promise<void>;
  autoAddAllFields: (extractedPaths: ExtractedPath[]) => void;
  setFieldMappings: (mappings: FieldMapping[]) => void;
  toggleField: (path: ExtractedPath, extractedPaths: ExtractedPath[]) => void;
  removeMapping: (path: string) => void;
  toggleMappingConfig: (jsonPath: string) => void;
  toggleExpand: (path: string) => void;
  // Helpers
  isConfigExpanded: (jsonPath: string) => boolean;
  isPathMapped: (path: string) => boolean;
  areAllChildrenMapped: (parentPath: string, extractedPaths: ExtractedPath[]) => boolean;
  guessFieldType: (valueType: string) => FieldType;
  getTopLevelPaths: (extractedPaths: ExtractedPath[]) => ExtractedPath[];
  getChildPaths: (parentPath: string, extractedPaths: ExtractedPath[]) => ExtractedPath[];
  hasChildren: (path: string, extractedPaths: ExtractedPath[]) => boolean;
}

export function useFieldMapping(): UseFieldMappingReturn {
  // ============================================
  // STATE - Use shallowRef for arrays
  // ============================================
  const fieldMappings = shallowRef<FieldMapping[]>([]);
  const existingFields = shallowRef<FieldDefinition[]>([]);
  const expandedPaths = shallowRef<Record<string, boolean>>({});
  const expandedConfigs = shallowRef<Record<string, boolean>>({});

  // ============================================
  // CONSTANTS
  // ============================================
  const fieldTypeOptions: FieldTypeOption[] = [
    { value: 'TEXT', label: 'Văn bản' },
    { value: 'TEXTAREA', label: 'Văn bản dài' },
    { value: 'NUMBER', label: 'Số' },
    { value: 'BOOLEAN', label: 'Có/Không' },
    { value: 'SELECT', label: 'Lựa chọn đơn' },
    { value: 'MULTISELECT', label: 'Lựa chọn nhiều' },
    { value: 'URL', label: 'Đường dẫn' },
    { value: 'DATE', label: 'Ngày' },
    { value: 'JSON', label: 'JSON' },
  ];

  // ============================================
  // HELPERS
  // ============================================

  function guessFieldType(valueType: string): FieldType {
    switch (valueType) {
      case 'number':
        return 'NUMBER';
      case 'boolean':
        return 'BOOLEAN';
      case 'array':
        return 'JSON';
      default:
        return 'TEXT';
    }
  }

  /**
   * Find existing field that matches the JSON path name
   * Returns the field if found, otherwise null
   */
  function findMatchingField(jsonPath: string): FieldDefinition | null {
    const fieldName = jsonPath.split('.').pop() || jsonPath;
    // Try exact match first (case-insensitive)
    const exactMatch = existingFields.value.find(
      (f) => f.field_key.toLowerCase() === fieldName.toLowerCase()
    );
    if (exactMatch) return exactMatch;

    // Try partial match (field_key contains the name or vice versa)
    const partialMatch = existingFields.value.find(
      (f) =>
        f.field_key.toLowerCase().includes(fieldName.toLowerCase()) ||
        fieldName.toLowerCase().includes(f.field_key.toLowerCase())
    );
    return partialMatch || null;
  }

  /**
   * Create a field mapping with auto-matching to existing fields
   */
  function createFieldMapping(p: ExtractedPath): FieldMapping {
    const matchingField = findMatchingField(p.path);

    if (matchingField) {
      // Use existing field
      return {
        json_path: p.path,
        sample_value: p.sample_value,
        value_type: p.value_type,
        field_definition_id: matchingField.id,
        create_new_field: false,
        new_field_label: matchingField.field_label,
        new_field_type: matchingField.field_type,
      };
    }

    // Create new field
    return {
      json_path: p.path,
      sample_value: p.sample_value,
      value_type: p.value_type,
      create_new_field: true,
      new_field_label: p.path.split('.').pop() || p.path,
      new_field_type: guessFieldType(p.value_type),
    };
  }

  function isPathMapped(path: string): boolean {
    return fieldMappings.value.some((m) => m.json_path === path);
  }

  function areAllChildrenMapped(parentPath: string, extractedPaths: ExtractedPath[]): boolean {
    const children = extractedPaths.filter(
      (p) => p.path.startsWith(parentPath + '.') && p.value_type !== 'object'
    );
    return children.every((c) => isPathMapped(c.path));
  }

  function isConfigExpanded(jsonPath: string): boolean {
    return !!expandedConfigs.value[jsonPath];
  }

  function getTopLevelPaths(extractedPaths: ExtractedPath[]): ExtractedPath[] {
    return extractedPaths.filter((p) => !p.path.includes('.') && !p.path.includes('['));
  }

  function getChildPaths(parentPath: string, extractedPaths: ExtractedPath[]): ExtractedPath[] {
    const prefix = parentPath + '.';
    const arrayPrefix = parentPath + '[';
    return extractedPaths
      .filter((p) => p.path.startsWith(prefix) || p.path.startsWith(arrayPrefix))
      .filter((p) => {
        const remaining = p.path.substring(parentPath.length + 1);
        return !remaining.includes('.') || remaining.startsWith('0]');
      });
  }

  function hasChildren(path: string, extractedPaths: ExtractedPath[]): boolean {
    return getChildPaths(path, extractedPaths).length > 0;
  }

  // ============================================
  // ACTIONS
  // ============================================

  async function loadFieldDefinitions(): Promise<void> {
    // Legacy field definitions API removed — no-op
    existingFields.value = [];
  }

  function setFieldMappings(mappings: FieldMapping[]): void {
    fieldMappings.value = mappings;
  }

  function autoAddAllFields(extractedPaths: ExtractedPath[]): void {
    const leafPaths = extractedPaths.filter((p) => p.value_type !== 'object');
    const newExpandedConfigs: Record<string, boolean> = {};

    fieldMappings.value = leafPaths.map((p) => {
      newExpandedConfigs[p.path] = false;
      return createFieldMapping(p);
    });

    expandedConfigs.value = newExpandedConfigs;
  }

  function toggleField(path: ExtractedPath, extractedPaths: ExtractedPath[]): void {
    const index = fieldMappings.value.findIndex((m) => m.json_path === path.path);

    if (index >= 0) {
      // Remove if exists
      const newMappings = [...fieldMappings.value];
      newMappings.splice(index, 1);

      // If it's an object/array parent, also remove children
      if (path.value_type === 'object' || path.value_type === 'array') {
        fieldMappings.value = newMappings.filter(
          (m) =>
            !m.json_path.startsWith(path.path + '.') && !m.json_path.startsWith(path.path + '[')
        );
      } else {
        fieldMappings.value = newMappings;
      }
    } else {
      // Add field
      if (path.value_type === 'object') {
        // Add all children of this object
        const children = extractedPaths.filter(
          (p) => p.path.startsWith(path.path + '.') && p.value_type !== 'object'
        );
        const newMappings = [...fieldMappings.value];

        for (const child of children) {
          if (!newMappings.some((m) => m.json_path === child.path)) {
            newMappings.push(createFieldMapping(child));
          }
        }

        fieldMappings.value = newMappings;
      } else {
        // Add single field
        fieldMappings.value = [...fieldMappings.value, createFieldMapping(path)];
      }
    }
  }

  function removeMapping(path: string): void {
    fieldMappings.value = fieldMappings.value.filter((m) => m.json_path !== path);
  }

  function toggleMappingConfig(jsonPath: string): void {
    expandedConfigs.value = {
      ...expandedConfigs.value,
      [jsonPath]: !expandedConfigs.value[jsonPath],
    };
  }

  function toggleExpand(path: string): void {
    expandedPaths.value = {
      ...expandedPaths.value,
      [path]: !expandedPaths.value[path],
    };
  }

  return {
    // State
    fieldMappings,
    existingFields,
    expandedPaths,
    expandedConfigs,
    // Constants
    fieldTypeOptions,
    // Actions
    loadFieldDefinitions,
    autoAddAllFields,
    setFieldMappings,
    toggleField,
    removeMapping,
    toggleMappingConfig,
    toggleExpand,
    // Helpers
    isConfigExpanded,
    isPathMapped,
    areAllChildrenMapped,
    guessFieldType,
    getTopLevelPaths,
    getChildPaths,
    hasChildren,
  };
}
