import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { hazardApi } from '../api/hazardApi';

// Default bounding box that covers all of Bengaluru
const DEFAULT_BENGALURU_BOUNDS = '12.85,77.45,13.10,77.80';

export const useHazards = (boundsStr = '') => {
  const queryClient = useQueryClient();
  const effectiveBounds = boundsStr || DEFAULT_BENGALURU_BOUNDS;

  // Query to fetch active hazards in the current map bounds
  const hazardsQuery = useQuery({
    queryKey: ['hazards', effectiveBounds],
    queryFn: () => hazardApi.getActiveHazards(effectiveBounds),
    enabled: true,
    refetchInterval: 15000, // Poll every 15s for live updates
    staleTime: 5000,
  });

  // Mutation to report a pothole
  const reportPotholeMutation = useMutation({
    mutationFn: hazardApi.reportPothole,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['hazards'] });
    },
  });

  // Mutation to verify a pothole
  const verifyPotholeMutation = useMutation({
    mutationFn: hazardApi.verifyPothole,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['hazards'] });
    },
  });

  // Mutation to create a construction zone
  const createConstructionMutation = useMutation({
    mutationFn: hazardApi.createConstruction,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['hazards'] });
    },
  });

  return {
    potholes: hazardsQuery.data?.potholes || [],
    constructionZones: hazardsQuery.data?.construction_zones || [],
    isLoading: hazardsQuery.isLoading,
    isError: hazardsQuery.isError,
    refetch: hazardsQuery.refetch,

    reportPothole: reportPotholeMutation.mutate,
    isReportingPothole: reportPotholeMutation.isPending,

    verifyPothole: verifyPotholeMutation.mutate,
    isVerifyingPothole: verifyPotholeMutation.isPending,

    createConstruction: createConstructionMutation.mutate,
    isCreatingConstruction: createConstructionMutation.isPending,
  };
};

export default useHazards;
