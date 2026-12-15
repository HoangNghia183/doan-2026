import {
	IExecuteFunctions,
	INodeExecutionData,
	INodeType,
	INodeTypeDescription,
} from 'n8n-workflow';

export class GetProducts implements INodeType {
	description: INodeTypeDescription = {
		displayName: 'Get Products',
		name: 'getProducts',
		icon: 'file:chatbot.svg',
		group: ['transform'],
		version: 1,
		description: 'Retrieve products from the e-commerce catalog',
		defaults: {
			name: 'Get Products',
		},
		inputs: ['main'],
		outputs: ['main'],
		credentials: [
			{
				name: 'chatbotApi',
				required: true,
			},
		],
		properties: [
			{
				displayName: 'Operation',
				name: 'operation',
				type: 'options',
				noDataExpression: true,
				options: [
					{
						name: 'Get All',
						value: 'getAll',
						description: 'Get all products',
					},
					{
						name: 'Search',
						value: 'search',
						description: 'Search products by query',
					},
					{
						name: 'Get by ID',
						value: 'getById',
						description: 'Get a specific product by ID',
					},
				],
				default: 'getAll',
			},
			{
				displayName: 'Product ID',
				name: 'productId',
				type: 'string',
				displayOptions: {
					show: {
						operation: ['getById'],
					},
				},
				default: '',
				required: true,
				description: 'The ID of the product to retrieve',
			},
			{
				displayName: 'Search Query',
				name: 'searchQuery',
				type: 'string',
				displayOptions: {
					show: {
						operation: ['search'],
					},
				},
				default: '',
				required: true,
				description: 'Search query for products',
			},
			{
				displayName: 'Limit',
				name: 'limit',
				type: 'number',
				displayOptions: {
					show: {
						operation: ['getAll', 'search'],
					},
				},
				default: 50,
				description: 'Maximum number of products to return',
			},
			{
				displayName: 'Include Variants',
				name: 'includeVariants',
				type: 'boolean',
				default: true,
				description: 'Whether to include product variants',
			},
		],
	};

	async execute(this: IExecuteFunctions): Promise<INodeExecutionData[][]> {
		const items = this.getInputData();
		const returnData: INodeExecutionData[] = [];
		const credentials = await this.getCredentials('chatbotApi');

		for (let i = 0; i < items.length; i++) {
			const operation = this.getNodeParameter('operation', i) as string;
			const includeVariants = this.getNodeParameter('includeVariants', i) as boolean;

			let endpoint = '';
			const queryParams = new URLSearchParams();

			if (includeVariants) {
				queryParams.append('include_variants', 'true');
			}

			if (operation === 'getAll') {
				const limit = this.getNodeParameter('limit', i) as number;
				queryParams.append('limit', limit.toString());
				endpoint = `/api/v1/products?${queryParams}`;
			} else if (operation === 'search') {
				const searchQuery = this.getNodeParameter('searchQuery', i) as string;
				const limit = this.getNodeParameter('limit', i) as number;
				queryParams.append('q', searchQuery);
				queryParams.append('limit', limit.toString());
				endpoint = `/api/v1/products/search?${queryParams}`;
			} else if (operation === 'getById') {
				const productId = this.getNodeParameter('productId', i) as string;
				endpoint = `/api/v1/products/${productId}?${queryParams}`;
			}

			const options = {
				method: 'GET',
				uri: `${credentials.apiUrl}${endpoint}`,
				json: true,
				headers: {
					Authorization: `Bearer ${credentials.apiToken}`,
				},
			};

			const response = await this.helpers.request(options);

			// If getAll or search, response is array, so split into multiple items
			if (Array.isArray(response)) {
				response.forEach((product: any) => {
					returnData.push({
						json: product,
						pairedItem: { item: i },
					});
				});
			} else {
				returnData.push({
					json: response,
					pairedItem: { item: i },
				});
			}
		}

		return [returnData];
	}
}
